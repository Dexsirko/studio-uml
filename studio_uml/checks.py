"""Counting ("Contrôle") and diagram checks based on the rules of the course."""
from . import model as M


def _name(n):
    d = n.d
    if d["kind"] == "lifeline":
        return n.title() or "participant"
    return d.get("name") or d.get("text") or M.NODE_KINDS.get(d["kind"], {}).get("label", d["kind"])


def counts(scene):
    t = scene.meta.get("type")
    ns = [n.d for n in scene.nodes.values()]
    es = [e.d for e in scene.edges.values()]

    def nk(*kinds):
        return sum(1 for d in ns if d["kind"] in kinds)

    def ek(*kinds):
        return sum(1 for d in es if d["kind"] in kinds)
    if t == "class":
        classes = [d for d in ns if d["kind"] == "class"]
        rows = [("classes", sum(1 for d in classes if d.get("stereotype") not in ("interface", "enumeration"))),
                ("interfaces", sum(1 for d in classes if d.get("stereotype") == "interface")),
                ("énumérations", sum(1 for d in classes if d.get("stereotype") == "enumeration")),
                ("associations", ek("association")), ("agrégations", ek("aggregation")),
                ("compositions", ek("composition")), ("héritages", ek("generalization")),
                ("réalisations", ek("realization")), ("dépendances", ek("dependency")),
                ("classes d'association", ek("assoc_class")), ("objets", nk("object")), ("liens", ek("link"))]
        keep = {"classes", "associations"}
    elif t == "object":
        rows = [("objets", nk("object")), ("liens", ek("link")), ("classes", nk("class"))]
        keep = {"objets", "liens"}
    elif t == "usecase":
        rows = [("acteurs", nk("actor")), ("cas d'utilisation", nk("usecase")), ("associations", ek("uc_assoc")),
                ("include", ek("include")), ("extend", ek("extend")), ("généralisations", ek("generalization"))]
        keep = {"acteurs", "cas d'utilisation", "associations"}
    elif t == "activity":
        rows = [("actions", nk("action")), ("décisions", nk("decision")), ("barres", nk("fork")),
                ("couloirs", nk("swimlane")), ("flux", ek("flow"))]
        keep = {"actions", "flux"}
    elif t == "state":
        rows = [("états", nk("state")), ("transitions", ek("transition")), ("choix", nk("choice"))]
        keep = {"états", "transitions"}
    else:
        rows = [("participants", nk("lifeline")), ("messages", ek(*M.MESSAGE_KINDS)),
                ("activations", nk("activation")), ("fragments", nk("fragment"))]
        keep = {"participants", "messages"}
    return [(k, v) for k, v in rows if v or k in keep]


def problems(scene):
    """Return a list of (level, message, item_id). level: 'erreur' | 'attention' | 'conseil'."""
    t = scene.meta.get("type")
    out = []
    nodes, edges = scene.nodes, scene.edges

    def add(level, msg, it):
        out.append((level, msg, it.d["id"] if it is not None else None))

    def incoming(n, kinds):
        return [e for e in n.edges if e.dst is n and e.kind in kinds]

    def outgoing(n, kinds):
        return [e for e in n.edges if e.src is n and e.kind in kinds]

    for n in nodes.values():
        k = n.d["kind"]
        if k in ("class", "actor", "usecase", "action", "state", "swimlane", "system", "object") \
                and not (n.d.get("name") or "").strip() and not (k == "object" and n.d.get("classname")):
            add("erreur", f"Un élément « {M.NODE_KINDS[k]['label']} » n'a pas de nom.", n)

    if t == "class":
        for n in nodes.values():
            d = n.d
            if d["kind"] != "class":
                continue
            nm = d.get("name", "")
            enum = d.get("stereotype") == "enumeration"
            if nm and nm[0].islower():
                add("conseil", f"« {nm} » : un nom de classe commence par une majuscule.", n)
            if not enum:
                for m in d.get("attrs", []):
                    if ":" not in m.get("text", ""):
                        add("attention", f"{nm} : l'attribut « {m['text']} » n'a pas de type (nom : Type).", n)
                    if not m.get("vis"):
                        add("conseil", f"{nm} : l'attribut « {m['text']} » n'a pas de visibilité (-, +, #).", n)
            for m in d.get("ops", []):
                if "(" not in m.get("text", ""):
                    add("attention", f"{nm} : la méthode « {m['text']} » doit avoir des parenthèses : nom(…).", n)
            if any(m.get("abstract") for m in d.get("ops", [])) and not d.get("abstract") \
                    and d.get("stereotype") != "interface":
                add("erreur", f"{nm} a une méthode abstraite : la classe doit être abstraite (nom en italique).", n)
            parents = [e for e in outgoing(n, {"generalization"}) if e.dst.d.get("stereotype") != "interface"]
            if len(parents) > 1:
                add("attention", f"{nm} hérite de {len(parents)} classes : en Java, une classe n'hérite que "
                                 "d'une seule classe (utilise des interfaces).", n)
        for e in edges.values():
            if e.kind in ("association", "aggregation", "composition"):
                a, b = _name(e.src), _name(e.dst)
                if not e.d.get("src_mult") and not e.d.get("dst_mult"):
                    add("attention", f"{e.kind.capitalize()} {a} — {b} : indique les multiplicités "
                                     "(« un A, combien de B ? » et l'inverse).", e)
                elif not e.d.get("src_mult") or not e.d.get("dst_mult"):
                    add("conseil", f"{e.kind.capitalize()} {a} — {b} : une seule multiplicité est indiquée.", e)
            if e.kind == "realization" and e.dst.d.get("stereotype") != "interface":
                add("erreur", f"Réalisation vers « {_name(e.dst)} » : la cible doit être une «interface».", e)
            if e.kind == "generalization" and e.dst.d.get("stereotype") == "interface" \
                    and e.src.d.get("stereotype") != "interface":
                add("attention", f"{_name(e.src)} → {_name(e.dst)} : une classe RÉALISE une interface "
                                 "(flèche pointillée), elle n'en hérite pas.", e)
            if e.kind == "composition":
                owners = [x for x in incoming(e.dst, {"composition"})]
                if len(owners) > 1:
                    add("erreur", f"« {_name(e.dst)} » appartient à plusieurs compositions : une partie "
                                  "n'a qu'un seul tout.", e.dst)

    elif t == "object":
        for n in nodes.values():
            if n.d["kind"] == "object" and not n.d.get("classname"):
                add("attention", f"L'objet « {n.d.get('name')} » doit indiquer sa classe : nom : Classe.", n)
        for e in edges.values():
            if e.kind == "link" and not e.d.get("name"):
                add("conseil", f"Lien {_name(e.src)} — {_name(e.dst)} : écris le rôle "
                               "(le nom de l'attribut qui référence l'autre objet).", e)
            for side in ("src_mult", "dst_mult"):
                if e.d.get(side):
                    add("erreur", "Un diagramme d'objets n'a pas de multiplicités.", e)
                    break

    elif t == "usecase":
        systems = [n for n in nodes.values() if n.d["kind"] == "system"]
        for n in nodes.values():
            k = n.d["kind"]
            inside = any(s.scene_rect().contains(n.scene_rect()) for s in systems)
            if k == "actor":
                if inside:
                    add("erreur", f"L'acteur « {_name(n)} » est dans la frontière du système : "
                                  "un acteur est toujours à l'extérieur.", n)
                if not n.edges:
                    add("attention", f"L'acteur « {_name(n)} » n'est relié à aucun cas.", n)
            if k == "usecase":
                if systems and not inside:
                    add("attention", f"Le cas « {_name(n)} » doit être dans le rectangle du système.", n)
                if not n.edges:
                    add("attention", f"Le cas « {_name(n)} » n'est relié à rien.", n)
        if not systems and any(n.d["kind"] == "usecase" for n in nodes.values()):
            add("conseil", "Ajoute le rectangle du système (frontière) avec son nom.", None)
        for e in edges.values():
            if e.kind == "uc_assoc" and e.src.d["kind"] == e.dst.d["kind"]:
                add("erreur", "Une association relie un acteur à un cas.", e)

    elif t == "activity":
        ini = [n for n in nodes.values() if n.d["kind"] == "initial"]
        fin = [n for n in nodes.values() if n.d["kind"] in ("final", "flowfinal")]
        if not ini:
            add("erreur", "Il manque le nœud initial (disque plein).", None)
        if not fin:
            add("erreur", "Il manque un nœud final (disque entouré).", None)
        for n in nodes.values():
            k = n.d["kind"]
            if k in ("action", "decision", "fork"):
                if not incoming(n, {"flow"}):
                    add("attention", f"« {_name(n)} » n'est jamais atteint (aucune flèche entrante).", n)
                if not outgoing(n, {"flow"}):
                    add("attention", f"« {_name(n)} » est un cul-de-sac (aucune flèche sortante).", n)
            if k == "decision":
                outs = outgoing(n, {"flow"})
                if len(outs) >= 2:
                    for e in outs:
                        g = e.d.get("name", "").strip()
                        if not (g.startswith("[") and g.endswith("]")):
                            add("erreur", "Chaque sortie d'une décision porte une garde entre crochets, "
                                          "par exemple [oui].", e)
            if k == "fork":
                if len(outgoing(n, {"flow"})) < 2 and len(incoming(n, {"flow"})) < 2:
                    add("conseil", "Une barre sert à bifurquer (plusieurs sorties) ou à joindre "
                                   "(plusieurs entrées).", n)
            if k == "action" and len(outgoing(n, {"flow"})) > 1:
                add("attention", f"« {_name(n)} » a plusieurs sorties : utilise un losange de décision "
                                 "ou une barre de bifurcation.", n)

    elif t == "state":
        if not any(n.d["kind"] == "initial" for n in nodes.values()):
            add("erreur", "Il manque l'état initial (disque plein).", None)
        for e in edges.values():
            if e.kind != "transition":
                continue
            if e.src.d["kind"] in ("initial", "choice"):
                continue
            if not e.d.get("name", "").strip():
                add("attention", f"Transition {_name(e.src)} → {_name(e.dst)} : indique l'événement "
                                 "(événement [garde] / action).", e)
        for n in nodes.values():
            if n.d["kind"] == "state" and not incoming(n, {"transition"}):
                add("attention", f"L'état « {_name(n)} » n'est jamais atteint.", n)
            if n.d["kind"] == "choice":
                for e in outgoing(n, {"transition"}):
                    if "[" not in e.d.get("name", ""):
                        add("erreur", "Chaque sortie d'un point de choix porte une garde [condition].", e)

    elif t == "sequence":
        for e in edges.values():
            if e.kind in ("msg_sync", "msg_async") and not e.d.get("name", "").strip():
                add("attention", f"Message {_name(e.src)} → {_name(e.dst)} sans nom.", e)
        for n in nodes.values():
            if n.d["kind"] == "lifeline" and not n.title():
                add("erreur", "Un participant n'a ni nom ni classe.", n)

    order = {"erreur": 0, "attention": 1, "conseil": 2}
    out.sort(key=lambda x: order[x[0]])
    return out


HELP = {
    "class": """
<p><b>Classe</b> : nom, attributs, méthodes.<br>
<code>- nom : String</code> &nbsp; <code>+ toString() : String</code><br>
<code>-</code> private · <code>+</code> public · <code>#</code> protected · souligné = static · italique = abstrait.</p>
<p><b>Multiplicités</b> (se lisent à l'autre bout du trait) :<br>
<code>1</code> exactement un · <code>0..1</code> facultatif · <code>*</code> ou <code>0..*</code> plusieurs ·
<code>1..*</code> au moins un · <code>3..5</code> bornes.</p>
<p><b>Choisir la relation</b><br>
A est un B ? → <b>héritage</b> (fille → mère)<br>
A respecte le contrat de B ? → <b>réalisation</b> (classe → «interface»)<br>
B est gardé dans un attribut de A ? → <b>association</b> (ou agrégation / composition), sinon <b>dépendance</b><br>
Les parties disparaissent avec le tout ? → <b>composition</b>, sinon agrégation ou association.<br>
<i>Dans le doute, la relation la plus faible qui reste juste.</i></p>
<p><b>Classe d'association</b> : relie d'abord les deux classes, puis tire un « lien de classe
d'association » depuis la classe jusque sur le trait.</p>""",
    "object": """
<p><b>Objet</b> : en haut <u>nomVariable : Classe</u>, en bas <code>attribut = valeur</code>
(texte entre guillemets).</p>
<p><b>Lien</b> : instance d'une association, étiqueté par le <b>rôle</b> (nom de l'attribut qui
référence l'autre objet). Une liste = un lien par élément.</p>
<p>Pas de multiplicité, pas de visibilité, pas de méthode : c'est l'état à un instant précis
(la dernière ligne du programme).</p>
<p>Un objet d'une sous-classe porte sa classe réelle (celle après <code>new</code>) et tous ses
attributs, hérités compris.</p>""",
    "usecase": """
<p><b>Acteur</b> (bonhomme) <b>hors</b> du rectangle ; <b>cas</b> (ellipse, verbe à l'infinitif)
<b>dans</b> le rectangle qui porte le nom du système.</p>
<p><b>Association</b> : trait simple acteur — cas.</p>
<p><b>«include»</b> : du cas de base vers le cas inclus (toujours exécuté).
Mots-clés : « toujours », « d'abord ».<br>
<b>«extend»</b> : de l'extension vers le cas de base (optionnel).
Mots-clés : « au besoin », « éventuellement », « peut ».</p>
<p><b>Généralisation</b> : flèche à triangle vide vers l'acteur ou le cas le plus général.</p>
<p>Un système externe (banque, pharmacie…) est aussi un acteur.</p>""",
    "activity": """
<p>Disque plein = <b>début</b>. Disque entouré = <b>fin</b>.<br>
<b>Action</b> : rectangle arrondi, verbe à l'infinitif.</p>
<p><b>Décision</b> : losange ; chaque sortie porte une garde entre crochets : <code>[oui]</code>,
<code>[stock suffisant]</code>. Un second losange (<b>fusion</b>) rassemble les chemins.</p>
<p><b>Boucle</b> : une décision dont un chemin revient en arrière.</p>
<p><b>Bifurcation / jointure</b> : barre épaisse ; la jointure attend la fin de toutes les branches.</p>
<p><b>Couloirs</b> : une bande par responsable ; chaque action dans le couloir de celui qui la fait.</p>""",
    "state": """
<p>Disque plein = <b>état initial</b>, disque entouré = <b>état final</b> (ignore tout).</p>
<p><b>Transition</b> : <code>événement [garde] / action</code><br>
événement : ce qui se produit · garde : condition · action : ce qui est exécuté.</p>
<p>Un événement sans transition dans l'état courant est <b>ignoré</b>.</p>
<p>Actions internes (2e compartiment) : <code>entry / …</code> à l'entrée, <code>do / …</code> pendant,
<code>exit / …</code> à la sortie.</p>
<p><b>Point de choix</b> (losange) : chaque sortie porte une garde.</p>""",
    "sequence": """
<p><b>Participant</b> : rectangle en haut, <b>ligne de vie</b> verticale en pointillé.
Le temps s'écoule de haut en bas.</p>
<p><b>Message synchrone</b> : pointe pleine (l'émetteur attend la réponse).<br>
<b>Asynchrone</b> : pointe ouverte. <b>Retour</b> : pointillé.</p>
<p><b>Barre d'activation</b> : rectangle étroit sur la ligne de vie, pendant que le participant
traite le message. Elle se colle toute seule à la ligne de vie la plus proche.</p>
<p><b>Fragments</b> : <code>alt</code> (alternative, avec [garde] et [sinon]), <code>loop</code> (boucle),
<code>opt</code> (facultatif). Une ligne par garde dans le panneau de droite.</p>
<p>Glisse un message vers le haut ou le bas pour changer l'ordre.</p>""",
}
