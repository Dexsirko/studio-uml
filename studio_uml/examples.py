"""Example projects reproducing the illustrations of the syllabus (not exercise solutions)."""
from . import model as M


def N(id_, kind, x, y, **kw):
    d = M.default_node(kind, x, y)
    d["id"] = id_
    d.update(kw)
    return d


def E(kind, src, dst, **kw):
    d = M.default_edge(kind, src, dst)
    d["id"] = f"{src}-{kind}-{dst}"
    if kind == "navigable":
        d["kind"], d["nav"] = "association", "dst"
    d.update(kw)
    return d


def mem(vis, text, static=False, abstract=False):
    return {"vis": vis, "text": text, "static": static, "abstract": abstract}


def diagram(name, dtype, nodes, edges, notes=""):
    return {"id": M.new_id(), "name": name, "type": dtype, "notes": notes, "nodes": nodes, "edges": edges}


def _classes():
    nodes = [
        N("dresseur", "class", 40, 60, name="Dresseur", attrs=[mem("-", "nom : String")],
          ops=[mem("+", "capturer(p : Pokemon)")]),
        N("pokemon", "class", 330, 50, name="Pokemon", abstract=True,
          attrs=[mem("#", "nom : String"), mem("#", "pv : int")],
          ops=[mem("+", "attaquer(cible : Pokemon)", abstract=True)]),
        N("attaque", "class", 650, 60, name="Attaque", attrs=[mem("-", "nom : String"), mem("-", "puissance : int")],
          ops=[]),
        N("pikachu", "class", 220, 260, name="Pikachu", attrs=[mem("-", "voltage : int")],
          ops=[mem("+", "attaquer(cible : Pokemon)")]),
        N("salameche", "class", 450, 260, name="Salameche", attrs=[mem("-", "chaleur : int")],
          ops=[mem("+", "attaquer(cible : Pokemon)")]),
    ]
    nodes[2]["show_ops"] = False
    edges = [
        E("aggregation", "dresseur", "pokemon", src_mult="0..1", dst_mult="0..6"),
        E("composition", "pokemon", "attaque", src_mult="1", dst_mult="1..4"),
        E("generalization", "pikachu", "pokemon"),
        E("generalization", "salameche", "pokemon"),
    ]
    return diagram("Pokémon (syllabus 1.3)", "class", nodes, edges,
                   "Exemple du syllabus, section 1.3 : une partie d'un jeu de combat de Pokémon.\n"
                   "Pokemon est abstraite (nom en italique). Losange vide = agrégation, losange plein = "
                   "composition, triangle vide = héritage.")


def _assoc_class():
    nodes = [
        N("dresseur", "class", 60, 80, name="Dresseur", attrs=[], ops=[], show_attrs=False, show_ops=False),
        N("arene", "class", 480, 80, name="Arene", attrs=[], ops=[], show_attrs=False, show_ops=False),
        N("defi", "class", 270, 200, name="Defi", attrs=[mem("-", "date : Date"), mem("-", "victoire : boolean")],
          ops=[], show_ops=False),
        N("note", "note", 470, 200, text="L'association porte elle-même des données : la date et le résultat "
                                         "de chaque défi.", w=190),
    ]
    edges = [E("association", "dresseur", "arene", src_mult="*", dst_mult="*")]
    edges.append(E("assoc_class", "defi", edges[0]["id"]))
    edges.append(E("anchor", "note", "defi"))
    return diagram("Classe d'association (syllabus 2.14)", "class", nodes, edges)


def _interface():
    nodes = [
        N("combattant", "interface", 270, 40, name="Combattant",
          ops=[mem("+", "attaquer(cible : Combattant)"), mem("+", "estKO() : boolean")]),
        N("pokemon", "class", 60, 230, name="Pokemon", attrs=[mem("#", "pv : int")],
          ops=[mem("+", "attaquer(cible : Combattant)"), mem("+", "estKO() : boolean")]),
        N("dresseur", "class", 480, 230, name="Dresseur", attrs=[mem("-", "pv : int")],
          ops=[mem("+", "attaquer(cible : Combattant)"), mem("+", "estKO() : boolean")]),
    ]
    edges = [E("realization", "pokemon", "combattant"), E("realization", "dresseur", "combattant")]
    return diagram("Interface Combattant (syllabus 2.20)", "class", nodes, edges,
                   "Pokemon et Dresseur n'ont aucun lien d'héritage, mais respectent le même contrat.")


def _objects():
    nodes = [
        N("sacha", "object", 40, 150, name="sacha", classname="Dresseur", slots=[["nom", "\"Sacha\""]]),
        N("pikachu", "object", 300, 40, name="pikachu", classname="Pikachu",
          slots=[["nom", "\"Pikachu\""], ["pv", "35"], ["voltage", "90"]]),
        N("salameche", "object", 300, 230, name="salameche", classname="Salameche",
          slots=[["nom", "\"Salameche\""], ["pv", "39"], ["chaleur", "70"]]),
        N("eclair", "object", 560, 40, name="eclair", classname="Attaque",
          slots=[["nom", "\"Éclair\""], ["puissance", "40"]]),
    ]
    edges = [E("link", "sacha", "pikachu", name="equipe"), E("link", "sacha", "salameche", name="equipe"),
             E("link", "pikachu", "eclair", name="attaques")]
    return diagram("Sacha et ses Pokémon (syllabus 1.4)", "object", nodes, edges,
                   "Un instantané : des objets précis avec leurs valeurs. Le nom s'écrit objet : Classe ; "
                   "les liens n'ont pas de multiplicité.")


def _usecase():
    nodes = [
        N("sys", "system", 160, 30, name="Distributeur automatique", w=420, h=380),
        N("client", "actor", 40, 170, name="Client"),
        N("banque", "actor", 640, 140, name="Système bancaire"),
        N("tech", "actor", 640, 330, name="Technicien"),
        N("choisir", "usecase", 190, 70, name="Choisir un produit", w=130, h=50),
        N("payer", "usecase", 190, 170, name="Payer", w=130, h=50),
        N("verifier", "usecase", 400, 160, name="Vérifier le paiement", w=140, h=56),
        N("recuperer", "usecase", 190, 270, name="Récupérer le produit", w=140, h=56),
        N("monnaie", "usecase", 380, 250, name="Rendre la monnaie", w=140, h=56),
        N("reappro", "usecase", 380, 340, name="Réapprovisionner", w=150, h=50),
    ]
    edges = [E("uc_assoc", "client", "choisir"), E("uc_assoc", "client", "payer"),
             E("uc_assoc", "client", "recuperer"), E("uc_assoc", "verifier", "banque"),
             E("uc_assoc", "tech", "reappro"), E("include", "payer", "verifier"),
             E("extend", "monnaie", "payer")]
    return diagram("Distributeur automatique (syllabus 1.10)", "usecase", nodes, edges,
                   "«include» : Payer comprend toujours Vérifier le paiement.\n"
                   "«extend» : Rendre la monnaie s'ajoute à Payer, seulement si c'est nécessaire.")


def _activity():
    nodes = [
        N("start", "initial", 239, 20),
        N("recevoir", "action", 180, 70, name="Recevoir la commande", w=140),
        N("stock", "decision", 200, 140, name="Article en stock ?"),
        N("informer", "action", 400, 150, name="Informer le client de la rupture", w=150),
        N("fin1", "final", 462, 240),
        N("fork", "fork", 120, 250, w=260),
        N("colis", "action", 90, 290, name="Préparer le colis", w=130),
        N("debiter", "action", 280, 290, name="Débiter le paiement", w=130),
        N("join", "fork", 120, 370, w=260),
        N("expedier", "action", 180, 410, name="Expédier la commande", w=140),
        N("fin2", "final", 237, 480),
    ]
    edges = [E("flow", "start", "recevoir"), E("flow", "recevoir", "stock"),
             E("flow", "stock", "informer", name="[non]"), E("flow", "informer", "fin1"),
             E("flow", "stock", "fork", name="[oui]"), E("flow", "fork", "colis"), E("flow", "fork", "debiter"),
             E("flow", "colis", "join"), E("flow", "debiter", "join"), E("flow", "join", "expedier"),
             E("flow", "expedier", "fin2")]
    return diagram("Traitement d'une commande (syllabus 1.11)", "activity", nodes, edges)


def _state():
    nodes = [
        N("ini", "initial", 30, 120),
        N("arrete", "state", 100, 110, name="Arrêté", w=110, h=44),
        N("demarrage", "state", 400, 110, name="Démarrage", w=120, h=44),
        N("marche", "state", 640, 100, name="En marche", activities="entry / activer le moteur", w=170),
        N("defaut", "state", 380, 260, name="En défaut", activities="entry / allumer le voyant", w=170),
    ]
    edges = [
        E("transition", "ini", "arrete"),
        E("transition", "arrete", "demarrage", name="bouton marche [porte fermée]"),
        E("transition", "demarrage", "marche", name="après 2 s"),
        E("transition", "marche", "arrete", name="bouton arrêt", points=[[720, 50], [150, 50]]),
        E("transition", "demarrage", "defaut", name="surcharge"),
        E("transition", "marche", "defaut", name="surcharge", points=[[720, 290]]),
        E("transition", "defaut", "arrete", name="acquittement", points=[[150, 290]]),
    ]
    return diagram("Convoyeur (syllabus 1.12)", "state", nodes, edges,
                   "Une transition s'écrit : événement [garde] / action.\n"
                   "Un état peut porter une action à son entrée : entry / allumer le voyant.")


def _sequence():
    nodes = [
        N("nav", "lifeline", 40, 20, name="Navigateur", classname="", h=380),
        N("srv", "lifeline", 260, 20, name="Serveur web", classname="", h=380),
        N("bdd", "lifeline", 480, 20, name="Base de données", classname="", h=380),
        N("a1", "activation", 0, 190, h=150),
        N("a2", "activation", 0, 220, h=60),
    ]
    nodes[3]["x"] = 260 + 60 - 7
    nodes[4]["x"] = 480 + 60 - 7
    edges = [
        E("msg_sync", "nav", "srv", name="1. SYN", y=100),
        E("msg_return", "srv", "nav", name="2. SYN-ACK", y=125),
        E("msg_sync", "nav", "srv", name="3. ACK", y=150),
        E("msg_sync", "nav", "srv", name="GET /produits", y=200),
        E("msg_sync", "srv", "bdd", name="SELECT * FROM produits", y=230),
        E("msg_return", "bdd", "srv", name="liste des produits", y=270),
        E("msg_return", "srv", "nav", name="200 OK (page HTML)", y=330),
    ]
    for e in edges:
        e["id"] += f"-{e['y']}"
    return diagram("Affichage d'une page web (syllabus 1.13)", "sequence", nodes, edges,
                   "Le temps s'écoule de haut en bas. Pointe pleine : appel synchrone ; pointillé : retour.")


def _project(*diagrams):
    return {"format": "studio-uml", "version": 1, "active": 0, "diagrams": list(diagrams)}


EXAMPLES = {
    "classes": ("Classes — Pokémon, classe d'association, interface",
                _project(_classes(), _assoc_class(), _interface())),
    "objects": ("Objets — Sacha et ses Pokémon", _project(_objects())),
    "usecase": ("Cas d'utilisation — Distributeur automatique", _project(_usecase())),
    "activity": ("Activité — Traitement d'une commande", _project(_activity())),
    "state": ("États-transitions — Convoyeur", _project(_state())),
    "sequence": ("Séquence — Affichage d'une page web", _project(_sequence())),
}
