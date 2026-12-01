"""Metadata for diagram types, node kinds and relation kinds (French UI)."""
import uuid

GRID = 10


def new_id():
    return uuid.uuid4().hex[:10]


# ── diagram types (questions taken from the syllabus, chapter 1) ──────────────
DIAGRAM_TYPES = {
    "class": {
        "label": "Diagramme de classes",
        "short": "Classes",
        "question": "De quoi le système est-il composé, et comment les éléments sont-ils reliés ?",
        "desc": "Classes, attributs, méthodes, associations, multiplicités, héritage, interfaces.",
    },
    "object": {
        "label": "Diagramme d'objets",
        "short": "Objets",
        "question": "Dans quel état sont les objets à un instant précis ?",
        "desc": "Objets « nom : Classe », valeurs des attributs et liens entre objets.",
    },
    "usecase": {
        "label": "Diagramme de cas d'utilisation",
        "short": "Cas d'utilisation",
        "question": "Qui utilise le système, et pour quoi faire ?",
        "desc": "Acteurs, cas d'utilisation, frontière du système, «include», «extend».",
    },
    "activity": {
        "label": "Diagramme d'activité",
        "short": "Activité",
        "question": "Quelles étapes suit un processus, avec quelles décisions ?",
        "desc": "Actions, décisions [gardes], bifurcations/jointures, couloirs.",
    },
    "state": {
        "label": "Diagramme d'états-transitions",
        "short": "États-transitions",
        "question": "Comment un élément réagit-il aux événements, selon son état ?",
        "desc": "États, transitions « événement [garde] / action », entry/do/exit.",
    },
    "sequence": {
        "label": "Diagramme de séquence",
        "short": "Séquence",
        "question": "Qui envoie quel message à qui, et dans quel ordre ?",
        "desc": "Lignes de vie, messages, barres d'activation, fragments alt/loop/opt.",
    },
}

# ── node kinds ──────────────────────────────────────────────────────────────
NODE_KINDS = {
    "class":      {"label": "Classe", "w": 160, "h": 80},
    "interface":  {"label": "Interface", "w": 160, "h": 60},   # creates a class with «interface»
    "enum":       {"label": "Énumération", "w": 140, "h": 80},  # class with «enumeration»
    "abstract":   {"label": "Classe abstraite", "w": 160, "h": 80},
    "object":     {"label": "Objet", "w": 160, "h": 60},
    "note":       {"label": "Note", "w": 150, "h": 60},
    "text":       {"label": "Texte libre", "w": 100, "h": 24},
    "actor":      {"label": "Acteur", "w": 50, "h": 80},
    "usecase":    {"label": "Cas d'utilisation", "w": 150, "h": 60},
    "system":     {"label": "Système (frontière)", "w": 360, "h": 320},
    "initial":    {"label": "Début / état initial", "w": 22, "h": 22},
    "final":      {"label": "Fin / état final", "w": 26, "h": 26},
    "flowfinal":  {"label": "Fin de flot", "w": 24, "h": 24},
    "action":     {"label": "Action", "w": 140, "h": 40},
    "decision":   {"label": "Décision / fusion", "w": 40, "h": 40},
    "fork":       {"label": "Bifurcation / jointure", "w": 160, "h": 8},
    "forkv":      {"label": "Barre verticale", "w": 8, "h": 120},
    "swimlane":   {"label": "Couloir (partition)", "w": 220, "h": 500},
    "state":      {"label": "État", "w": 130, "h": 46},
    "choice":     {"label": "Point de choix", "w": 30, "h": 30},
    "lifeline":   {"label": "Participant", "w": 120, "h": 360},
    "actorline":  {"label": "Acteur (ligne de vie)", "w": 80, "h": 360},
    "activation": {"label": "Barre d'activation", "w": 14, "h": 80},
    "fragment":   {"label": "Fragment (alt, loop, opt)", "w": 320, "h": 160},
}

# kinds stored in files (the palette aliases map onto these)
ALIASES = {"interface": "class", "enum": "class", "abstract": "class",
           "forkv": "fork", "actorline": "lifeline"}

CONTAINERS = {"system", "swimlane", "fragment"}

# ── relation kinds ─────────────────────────────────────────────────────────
# dash: dashed line ; src/dst: head drawn at that end ; stereo: fixed label
EDGE_KINDS = {
    "association":    {"label": "Association", "hint": "Relie deux classes. Ajoute les multiplicités dans le panneau de droite."},
    "navigable":      {"label": "Association navigable", "hint": "Flèche vers la classe que l'on peut atteindre."},
    "aggregation":    {"label": "Agrégation", "hint": "Glisse du TOUT vers la PARTIE (losange vide côté tout : les parties survivent)."},
    "composition":    {"label": "Composition", "hint": "Glisse du TOUT vers la PARTIE (losange plein : les parties meurent avec le tout)."},
    "generalization": {"label": "Héritage / généralisation", "hint": "Glisse de la classe FILLE vers la classe MÈRE (« un A est un B »)."},
    "realization":    {"label": "Réalisation d'interface", "hint": "Glisse de la CLASSE vers l'INTERFACE qu'elle réalise."},
    "dependency":     {"label": "Dépendance «use»", "hint": "Utiliser sans garder : glisse de la classe qui utilise vers la classe utilisée."},
    "assoc_class":    {"label": "Lien de classe d'association", "hint": "Glisse de la classe d'association vers le TRAIT de l'association."},
    "link":           {"label": "Lien (objets)", "hint": "Relie deux objets ; écris le rôle (nom de l'attribut) sur le lien."},
    "anchor":         {"label": "Lien de note", "hint": "Relie une note à n'importe quel élément."},
    "uc_assoc":       {"label": "Association acteur – cas", "hint": "Relie un acteur à un cas qu'il déclenche."},
    "include":        {"label": "«include»", "hint": "Glisse du cas de BASE vers le cas INCLUS (toujours exécuté)."},
    "extend":         {"label": "«extend»", "hint": "Glisse de l'EXTENSION (option) vers le cas de BASE."},
    "flow":           {"label": "Flux (flèche)", "hint": "Enchaîne deux étapes. Sur une sortie de décision, écris la garde : [oui]."},
    "transition":     {"label": "Transition", "hint": "Écris « événement [garde] / action » sur la transition."},
    "msg_sync":       {"label": "Message synchrone", "hint": "Pointe pleine : l'émetteur attend la réponse. Glisse d'une ligne de vie à l'autre."},
    "msg_async":      {"label": "Message asynchrone", "hint": "Pointe ouverte : l'émetteur n'attend pas."},
    "msg_return":     {"label": "Message de retour", "hint": "Pointillé : la réponse revient à l'appelant."},
}

EDGE_STYLE = {
    "association":    dict(dash=False, src=None, dst=None),
    "navigable":      dict(dash=False, src=None, dst="open"),
    "aggregation":    dict(dash=False, src="diamond", dst=None),
    "composition":    dict(dash=False, src="diamond_filled", dst=None),
    "generalization": dict(dash=False, src=None, dst="triangle"),
    "realization":    dict(dash=True, src=None, dst="triangle"),
    "dependency":     dict(dash=True, src=None, dst="open"),
    "assoc_class":    dict(dash=True, src=None, dst=None),
    "link":           dict(dash=False, src=None, dst=None),
    "anchor":         dict(dash=True, src=None, dst=None, thin=True),
    "uc_assoc":       dict(dash=False, src=None, dst=None),
    "include":        dict(dash=True, src=None, dst="open", stereo="«include»"),
    "extend":         dict(dash=True, src=None, dst="open", stereo="«extend»"),
    "flow":           dict(dash=False, src=None, dst="open"),
    "transition":     dict(dash=False, src=None, dst="open"),
    "msg_sync":       dict(dash=False, src=None, dst="filled"),
    "msg_async":      dict(dash=False, src=None, dst="open"),
    "msg_return":     dict(dash=True, src=None, dst="open"),
}

MESSAGE_KINDS = {"msg_sync", "msg_async", "msg_return"}
CLASS_RELATIONS = ["association", "navigable", "aggregation", "composition",
                   "generalization", "realization", "dependency"]
HAS_ENDS = {"association", "navigable", "aggregation", "composition", "link"}

ACTIVITY_NODES = {"initial", "final", "flowfinal", "action", "decision", "fork"}
STATE_NODES = {"initial", "final", "state", "choice"}
SEQ_NODES = {"lifeline", "activation"}


def can_connect(kind, src, dst):
    """Return None if allowed, else an explanation (src/dst are stored node kinds; dst may be 'edge')."""
    s, t = src, dst
    if kind == "anchor":
        return None if "note" in (s, t) else "Un lien de note doit partir d'une note ou y arriver."
    if kind == "assoc_class":
        return None if s == "class" and t == "edge" else \
            "Glisse depuis la classe d'association jusque sur le trait de l'association."
    if t == "edge":
        return "Ce type de relation doit arriver sur un élément, pas sur un trait."
    if kind in CLASS_RELATIONS:
        if kind == "generalization" and s == t and s in ("class", "actor", "usecase"):
            return None
        return None if s == "class" and t == "class" else "Cette relation relie deux classes."
    if kind == "link":
        return None if s == "object" and t == "object" else "Un lien relie deux objets."
    if kind == "uc_assoc":
        return None if {s, t} == {"actor", "usecase"} else "Une association relie un acteur et un cas d'utilisation."
    if kind in ("include", "extend"):
        return None if s == "usecase" and t == "usecase" else "«include» et «extend» relient deux cas d'utilisation."
    if kind == "flow":
        if s not in ACTIVITY_NODES or t not in ACTIVITY_NODES:
            return "Un flux relie des éléments d'activité (actions, décisions, barres, début/fin)."
        if s in ("final", "flowfinal"):
            return "Rien ne sort d'un nœud final."
        if t == "initial":
            return "Rien n'entre dans le nœud initial."
        return None
    if kind == "transition":
        if s not in STATE_NODES or t not in STATE_NODES:
            return "Une transition relie des états."
        if s == "final":
            return "Rien ne sort d'un état final."
        if t == "initial":
            return "Rien n'entre dans l'état initial."
        return None
    if kind in MESSAGE_KINDS:
        return None if s in SEQ_NODES and t in SEQ_NODES else "Un message relie deux lignes de vie."
    return None


def default_node(kind, x, y):
    """Build the stored dict for a new node created from palette kind `kind`."""
    meta = NODE_KINDS[kind]
    stored = ALIASES.get(kind, kind)
    d = {"id": new_id(), "kind": stored, "x": x, "y": y, "w": meta["w"], "h": meta["h"]}
    if stored == "class":
        d.update(name="Classe", stereotype="", abstract=False, attrs=[], ops=[],
                 show_attrs=True, show_ops=True)
        if kind == "interface":
            d.update(name="Interface", stereotype="interface", show_attrs=False,
                     ops=[{"vis": "+", "text": "methode() : void", "static": False, "abstract": False}])
        elif kind == "enum":
            d.update(name="Enumeration", stereotype="enumeration", show_ops=False,
                     attrs=[{"vis": "", "text": "VALEUR_1", "static": False, "abstract": False},
                            {"vis": "", "text": "VALEUR_2", "static": False, "abstract": False}])
        elif kind == "abstract":
            d.update(name="ClasseAbstraite", abstract=True)
        else:
            d.update(attrs=[{"vis": "-", "text": "attribut : Type", "static": False, "abstract": False}],
                     ops=[{"vis": "+", "text": "methode() : void", "static": False, "abstract": False}])
    elif stored == "object":
        d.update(name="objet", classname="Classe", slots=[["attribut", "valeur"]])
    elif stored == "note":
        d.update(text="Note")
    elif stored == "text":
        d.update(text="Texte")
    elif stored == "actor":
        d.update(name="Acteur")
    elif stored == "usecase":
        d.update(name="Cas d'utilisation")
    elif stored == "system":
        d.update(name="Système")
    elif stored == "action":
        d.update(name="Action")
    elif stored == "decision":
        d.update(name="")
    elif stored == "fork":
        d.update(orient="v" if kind == "forkv" else "h")
    elif stored == "swimlane":
        d.update(name="Couloir")
    elif stored == "state":
        d.update(name="État", activities="")
    elif stored == "choice":
        d.update(name="")
    elif stored == "lifeline":
        d.update(name="", classname="Classe", actor=(kind == "actorline"))
        if kind == "actorline":
            d.update(name="Utilisateur", classname="")
    elif stored == "fragment":
        d.update(operator="alt", guards=["[condition]", "[sinon]"], seps=[0.5])
    elif stored in ("initial", "final", "flowfinal", "activation"):
        pass
    return d


def default_edge(kind, src_id, dst_id):
    d = {"id": new_id(), "kind": kind, "src": src_id, "dst": dst_id, "name": "",
         "points": [], "labels": {}, "route": "straight"}
    if kind in HAS_ENDS:
        d.update(src_mult="", src_role="", dst_mult="", dst_role="")
    if kind == "dependency":
        d["name"] = "«use»"
    if kind in ("generalization", "realization"):
        d["route"] = "ortho"
    return d


MULTIPLICITIES = ["", "1", "0..1", "*", "0..*", "1..*", "2", "3", "0..6", "1..4", "3..5"]
VISIBILITIES = ["+", "-", "#", "~", ""]
FRAGMENT_OPERATORS = ["alt", "opt", "loop", "par", "break", "critical", "ref", "seq", "neg"]
STEREOTYPES = ["", "interface", "enumeration", "abstract", "entity", "boundary", "control", "utility"]

NODE_FILLS = {  # name -> (fill, border) used when a node has a custom colour
    "": None,
    "Vert HELHa": ("#DFF1F0", "#00736E"),
    "Bleu": ("#E7EEFB", "#3A5A9B"),
    "Vert": ("#E5F4EA", "#2E7D4F"),
    "Jaune": ("#FFF6D6", "#9A7B12"),
    "Gris": ("#EEEFF1", "#5B616B"),
    "Blanc": ("#FFFFFF", "#1F2328"),
}
