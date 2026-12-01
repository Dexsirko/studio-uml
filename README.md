<p align="center">
  <img src="packaging/icons/studio-uml-128.png" width="96" alt="Studio UML icon">
</p>

<h1 align="center">Studio UML</h1>

<p align="center">
  <b>A StarUML-style UML diagram editor built for the HELHa <i>Formalisation et modélisation</i> course.</b><br>
  Draw with the mouse · check against the course rules · export to PNG / SVG / PDF<br>
  Windows · Linux (Mint, Ubuntu, Debian, Fedora, Arch…)
</p>

<p align="center">
  <a href="../../releases/latest"><b>⬇ Download the latest release</b></a>
</p>

![Class diagram editor](docs/editeur-classes.png)

## 🇫🇷 En bref

**Studio UML** est un éditeur de diagrammes UML à la souris, à la manière de StarUML. Il est pensé pour le cours *Formalisation et modélisation* du bachelier en Informatique industrielle (HELHa Charleroi) et fonctionne pour **n'importe quel exercice**.

| Ton système | Télécharge (onglet [Releases](../../releases/latest)) |
|---|---|
| **Windows 10/11** | `StudioUML-…-windows-x64-setup.exe`, puis double-clic. Une version portable existe aussi en `.zip`. |
| **Linux Mint / Ubuntu / Debian** | `studio-uml_…_all.deb`, puis double-clic, ou `sudo apt install ./studio-uml_…_all.deb` |
| **Autres Linux** (Fedora, Arch…) | `StudioUML-…-x86_64.AppImage`, puis `chmod +x` et lancement |

> Sous Windows, SmartScreen peut afficher « Windows a protégé votre ordinateur », parce que l'application n'est pas signée. Clique sur *Informations complémentaires → Exécuter quand même*.

**Comment dessiner :**

- Choisis un outil à gauche, puis clique ou glisse sur la feuille.
- Pour relier deux éléments, tire de l'un à l'autre.
- Double-clic pour écrire dans un élément.
- **F7** vérifie le diagramme avec les règles du cours.
- **Ctrl+E** exporte en PNG.

## Features

- **The six diagrams drawn in the course:**

  | Diagram | Elements | Relations |
  |---|---|---|
  | **Class** | class, abstract class, interface, enumeration | association (with navigability), aggregation, composition, inheritance, realization, «use» dependency, association class |
  | **Object** | object `name : Class` with its attribute values | links |
  | **Use case** | actors, use cases, system boundary | «include», «extend» |
  | **Activity** | actions, decisions with `[guards]`, fork/join bars, swimlanes | |
  | **State machine** | states with `entry/do/exit`, choice points | transitions `event [guard] / action` |
  | **Sequence** | lifelines, activation bars, alt/loop/opt fragments | sync, async and return messages |

- **StarUML-like editing:**
  - tool palette with click-to-place or drag & drop;
  - in-place text editing and an inspector panel for multiplicities, roles, navigability and colours;
  - resize handles, bendable connectors, draggable labels;
  - align and distribute;
  - unlimited undo/redo, copy/paste;
  - several diagrams per project (`.huml`), with crash recovery.
- **Checks based on the course rules (F7)**, for example:
  - missing multiplicities;
  - a class "inheriting" from an interface;
  - an abstract method in a concrete class;
  - an actor inside the system boundary;
  - decision outputs without `[guard]`;
  - unreachable states.

  A live **"Contrôle" counter** (actors, use cases, «include»…) lets you compare with the exercise sheets.
- **Export:** PNG (1×–4×, white or transparent), SVG and PDF, in HELHa colours or black & white. You can also copy the image to the clipboard.
- **Statement tab:** paste the exercise text and it is saved with the diagram.
- The **syllabus illustrations** are bundled as examples: Pokémon, vending machine, order processing, conveyor, web page.
- Colours follow the **HELHa** palette (teal `#009790`, slate `#3F4A56`), and the bundled DejaVu fonts make diagrams render identically on Windows and Linux.

| | |
|---|---|
| ![Use case](docs/exemple-usecase.png) | ![Activity](docs/exemple-activity.png) |
| ![Sequence](docs/exemple-sequence.png) | ![State machine](docs/exemple-state.png) |

## Install

### From a release (recommended)

| OS | File |
|---|---|
| Windows 10/11 x64 | `StudioUML-<version>-windows-x64-setup.exe` (installer, `.huml` association) or `…-portable.zip` |
| Debian / Ubuntu / Linux Mint | `studio-uml_<version>_all.deb`: `sudo apt install ./studio-uml_<version>_all.deb` |
| Any x86_64 Linux | `StudioUML-<version>-x86_64.AppImage`: `chmod +x StudioUML-*.AppImage && ./StudioUML-*.AppImage` |
| Linux, no integration | `StudioUML-<version>-linux-x86_64.tar.gz`, then run `StudioUML/studio-uml` |

macOS is not supported.

### From source

You need Python ≥ 3.8 and PyQt5.

```bash
git clone https://github.com/Dexsirko/studio-uml.git
cd studio-uml
./install.sh                         # Mint/Ubuntu/Debian: apt deps + menu entry + .huml association
# or, on any OS:
pipx install git+https://github.com/Dexsirko/studio-uml.git
# or just run it:
pip install PyQt5 && python -m studio_uml
```

## Keyboard shortcuts

| Key | Action | Key | Action |
|---|---|---|---|
| Ctrl+N | New diagram | Ctrl+S | Save |
| Ctrl+Z / Ctrl+Y | Undo / redo | Ctrl+E | Export |
| Ctrl+C / V / D | Copy / paste / duplicate | Del | Delete |
| Enter / F2 | Edit text | Arrows | Nudge (Shift: 1 px) |
| Ctrl+wheel | Zoom | Ctrl+0 | Fit |
| Middle-drag | Pan | Ctrl+G | Grid & snapping |
| F7 | Check diagram | Esc | Back to selection |

## Development

```bash
pip install PyQt5
python -m studio_uml                      # run
python -m studio_uml --selftest out/      # render every example to PNG/SVG/PDF
QT_QPA_PLATFORM=offscreen python tests/test_gui_flows.py
QT_QPA_PLATFORM=offscreen python tests/test_gui_gestures.py
```

| Path | Content |
|---|---|
| `studio_uml/model.py` | diagram types, element kinds, connection rules |
| `studio_uml/items.py` | how each UML element and relation is drawn |
| `studio_uml/scene.py` | tools, undo, clipboard, inline editing |
| `studio_uml/checks.py` | course rules and the "Contrôle" counter |
| `studio_uml/props.py` | inspector panel |
| `studio_uml/main.py` | main window, export, project files |
| `packaging/` | PyInstaller spec, Inno Setup script, `.deb` and AppImage builders |

**Releases:** push a tag `vX.Y.Z` and GitHub Actions does the rest:

1. tests on Linux and Windows;
2. builds the Windows installer and portable zip, the AppImage, tarball and `.deb`;
3. self-tests every frozen binary;
4. publishes the release.

## License

The code is under the [MIT](LICENSE) license. The bundled DejaVu fonts are under the Bitstream Vera license (see [`studio_uml/fonts/LICENSE-DejaVu.txt`](studio_uml/fonts/LICENSE-DejaVu.txt)).

*This is a personal student tool. It is not affiliated with or endorsed by HELHa; the colours are only inspired by its visual identity.*
