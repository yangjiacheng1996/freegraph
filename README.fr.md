# freegraph

![freegraph logo](docs/assets/logo.svg)

> **freegraph · moteur d'exécution de graphes sans dépendances** — transformez des flux multi-étapes qui interrompent, nécessitent une validation et doivent être rejoués en programmes graphes fiables.

![freegraph badges](docs/assets/badges.svg)

[简体中文](README.md) · [繁體中文](README.zh-TW.md) · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · **Français** · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md) · [Русский](README.ru.md) · [Polski](README.pl.md) · [Nederlands](README.nl.md) · [Svenska](README.sv.md) · [Türkçe](README.tr.md) · [العربية](README.ar.md) · [فارسی](README.fa.md)

> **Statut** : toutes les capacités v1.0 sont livrées ; la ligne de version est encore le
> placeholder `0.0.x` et quittera cette ligne lors du packaging v1.0.

> **Implémentation indépendante** : freegraph est une implémentation indépendante et **n'est pas
> un produit de LangChain Inc.** — aucune affiliation, autorisation ni partenariat avec LangChain /
> LangGraph / LangSmith. Ces noms n'apparaissent que pour décrire la **cible de compatibilité d'API**
> (des API homonymes facilitent la migration) et n'impliquent aucune affiliation ; la matrice
> d'équivalence par symbole se trouve dans **`COMPAT.md`** à la racine du dépôt (source unique de vérité).

![freegraph overview: zero-dependency graph runtime](docs/assets/hero.svg)

Trois promesses publiques :

| Promesse | Signification |
|---|---|
| **Zéro compte** | aucun compte, clé d'API ou clé de licence requis |
| **Zéro sortie réseau** | freegraph **lui-même** n'initie jamais de connexion sortante et ne bloque jamais le code utilisateur qui se connecte à Internet |
| **Zéro dépendance d'exécution tierce** | l'installation de base n'installe aucun paquet tiers — après `pip install freegraph`, site-packages ne contient que freegraph |

## Pourquoi freegraph

- **80 % de la valeur réside dans l'exécution** : réducteurs d'état, routage conditionnel, éventail
  parallèle, sous-graphes, interruption / reprise, persistance par points de contrôle, voyage dans le
  temps, nouvelles tentatives / cache / délais d'expiration au niveau des nœuds, Store de mémoire à
  long terme et surface asynchrone complète — pas un outil de dessin, mais un noyau d'exécution
  interruptible, reprenable et observable pour les flux multi-étapes.
- **Les données sont exportables et appelables** : la structure du graphe s'exporte en texte mermaid /
  véritable PNG local / format d'échange JSON ; les flux d'événements et traces d'exécution s'exportent
  vers des plateformes tierces (OTLP → Langfuse / Phoenix / OpenLIT) ; les API d'historique d'état et
  d'interrogation de traces sont laissées aux tiers pour qu'ils construisent leurs propres outils
  IDE / RPA.
- **Zéro fardeau** : zéro dépendance d'exécution tierce, zéro sortie réseau, zéro compte ;
  Python ≥ 3.11, bibliothèque standard uniquement.

| Vous construisez… | freegraph fournit |
|---|---|
| Agent Loop | état des messages, boucles d'outils, validation humaine, mémoire de session, sortie en streaming |
| RPA / outils d'automatisation | un noyau d'orchestration fiable : nouvelle tentative / délai d'expiration / validation / reprise depuis un point d'arrêt / audit de rejeu |
| IDE de workflows visuels | structure du graphe, flux d'événements en direct, historique d'état, points d'accroche pour l'interrogation de traces et format d'échange JSON |

## Architecture en un coup d'œil

```
freegraph.graph         ← the only public facade: StateGraph / START / END / Send / Command /
                          interrupt / RunConfig / get_stream_writer / MessagesState /
                          add_messages / get_store
freegraph.contracts     ← contracts layer: data carriers / Checkpointer / Store / Graph data
                          classes / stream projections / error families
freegraph.runtime       ← execution kernel: superstep loop · channels · routing · retry ·
                          interrupt · scheduling
freegraph.persistence   ← persistence: MemorySaver / SqliteSaver / AsyncSqliteSaver /
                          InMemoryStore / SqliteStore / AsyncSqliteStore
freegraph.observability ← observability: trace storage & query · OTLP export · model / tool
                          child spans
freegraph.rendering     ← rendering kernel: local SVG / PNG rendering (zero dependency · zero egress)
```

Les développeurs n'importent que les symboles de façade depuis `freegraph.graph` ; importez depuis le
sous-paquet correspondant lorsque vous avez besoin de classes de données / persistance / observabilité / rendu.

## 19 fonctionnalités clés (illustrées une par une)

> Présentées dans l'ordre recommandé — **la boucle d'outils Agent en tête**, puis le reste des
> capacités d'exécution. Chaque illustration est produite par le moteur de rendu local de freegraph
> (même noyau SVG / PNG · zéro sortie réseau · zéro dépendance tierce) ; chaque fonctionnalité
> dispose d'un script de preuve exécutable qui génère un rapport HTML. Exécutez-les tous :
> `python harness/demo/features/run_all.py` → ouvrez `harness/demo/features/out/INDEX.html`.
> La documentation développeur sous `docs/` est actuellement rédigée en chinois ; les preuves
> exécutables et les schémas documentés sont indépendants de la langue.

| Illustration | Fonctionnalité (introduction + docs + script de preuve) |
|---|---|
| ![Agent tool loop](docs/assets/feature-19-agent-loop.svg) | ⭐ **Boucle d'outils Agent**<br>Le scénario phare : le nœud modèle émet `tool_calls` à la demande, une arête conditionnelle route vers le nœud d'outils qui exécute et renvoie un ToolMessage, puis retour au modèle jusqu'à la réponse finale ; compatible streaming, avec points de contrôle, et une validation humaine peut être insérée.<br>[docs](docs/features/19_agent_loop.md) · [preuve](harness/demo/features/19_agent_loop.py) |
| ![Graph building](docs/assets/feature-01-graph-building.svg) | **Construction et validation de graphe**<br>Déclarez les nœuds, arêtes statiques, arêtes conditionnelles, arêtes de jointure multi-sources et le sucre syntaxique en une ligne avec le `StateGraph` identique à l'amont ; la validation à la construction échoue explicitement sur une entrée illégale ; rien ne s'exécute avant `compile()`.<br>[docs](docs/features/01_graph_building.md) · [preuve](harness/demo/features/01_graph_building.py) |
| ![State & reducers](docs/assets/feature-02-state-reducers.svg) | **État et réducteurs**<br>Schémas TypedDict / dataclass / duck ; réducteurs `Annotated` vs écrasement de champ simple ; `MessagesState` + `add_messages` intégrés pour ajouter / remplacer / supprimer par identifiant de message.<br>[docs](docs/features/02_state_reducers.md) · [preuve](harness/demo/features/02_state_reducers.py) |
| ![Conditional routing](docs/assets/feature-03-conditional-routing.svg) | **Routage conditionnel**<br>Choisissez l'étape suivante à partir de l'état d'exécution : le routeur voit les écritures fraîches du nœud source ; `path_map` sous trois formes, renvoyez `END` pour arrêter, renvoyez une séquence pour des cibles parallèles dans le même tour.<br>[docs](docs/features/03_conditional_routing.md) · [preuve](harness/demo/features/03_conditional_routing.py) |
| ![Streaming](docs/assets/feature-04-streaming.svg) | **Streaming**<br>Sept `stream_mode`s (values / updates / checkpoints / tasks / debug / messages / custom), l'enveloppe v2, `get_stream_writer()` pour des événements personnalisés dans les nœuds, et les projections `stream_events()`.<br>[docs](docs/features/04_streaming.md) · [preuve](harness/demo/features/04_streaming.py) |
| ![Checkpoints & sessions](docs/assets/feature-05-checkpointing.svg) | **Points de contrôle et sessions**<br>`MemorySaver` / `SqliteSaver` conservent et isolent les instantanés par `thread_id` ; `get_state` / `get_state_history`, copie / suppression de thread ; Sqlite survit aux redémarrages de processus ; **sérialisation duck-typed générique** (`TypeCodec` + `with_registered_types`) permet aux types enregistrés (p. ex. objets de messages Pydantic) d'effectuer un aller-retour sur le disque — **aucune dépendance pydantic · désérialisation contrôlée (lookup du registre uniquement · n'importe jamais par chemin)**.<br>[docs](docs/features/05_checkpointing.md) · [preuve](harness/demo/features/05_checkpointing.py) |
| ![Time travel](docs/assets/feature-06-time-travel.svg) | **Voyage dans le temps**<br>Rejouez n'importe quel instantané historique ; `update_state` réécrit l'état et crée une nouvelle chronologie sans polluer l'originale ; `bulk_update_state` pour des chaînes ordonnées de super-étapes.<br>[docs](docs/features/06_time_travel.md) · [preuve](harness/demo/features/06_time_travel.py) |
| ![Human-in-the-loop](docs/assets/feature-07-hitl.svg) | **Humain dans la boucle**<br>`interrupt(payload)` suspend un nœud et le persiste ; reprise depuis l'extérieur avec `Command(resume=value)` ; points d'arrêt statiques et mappages de reprise par identifiant pour les interruptions parallèles.<br>[docs](docs/features/07_hitl.md) · [preuve](harness/demo/features/07_hitl.py) |
| ![Command primitive](docs/assets/feature-08-command.svg) | **Primitive Command**<br>Un nœud renvoie `Command(update=..., goto=...)` pour mettre à jour l'état et router en une étape ; listes de commandes pour des cibles parallèles ; `Command(resume=...)` pour reprendre.<br>[docs](docs/features/08_command.md) · [preuve](harness/demo/features/08_command.py) |
| ![Send fan-out](docs/assets/feature-09-fanout.svg) | **Fan-out Send**<br>Décidez du parallélisme à l'exécution : renvoyez `Send` / `list[Send]` pour map-reduce et réduisez les résultats ; les descripteurs à 5 clés des tâches fan-out sont reconstructibles à partir des flux trace + tasks.<br>[docs](docs/features/09_fanout.md) · [preuve](harness/demo/features/09_fanout.py) |
| ![Subgraphs](docs/assets/feature-10-subgraphs.svg) | **Sous-graphes et traversée des couches**<br>Réutilisez un sous-graphe compilé comme nœud parent partageant l'état ; `get_graph(xray=True)` le développe ; les interruptions enfants remontent au parent ; `Command.PARENT` rend le contrôle en amont.<br>[docs](docs/features/10_subgraphs.md) · [preuve](harness/demo/features/10_subgraphs.py) |
| ![defer finalizer](docs/assets/feature-11-defer.svg) | **Finaliseur global defer**<br>`add_node(..., defer=True)` s'exécute une fois après que tout le graphe est devenu silencieux — pour les fins de résumé / nettoyage / notification ; fonctionne avec le fan-out et les branches parallèles.<br>[docs](docs/features/11_defer.md) · [preuve](harness/demo/features/11_defer.py) |
| ![Node policies](docs/assets/feature-12-node-policies.svg) | **Politiques de nœud**<br>Six mots-clés d'`add_node` : `retry_policy`, `cache_policy`, `error_handler`, `timeout`, `input_schema`, `trace_policy`.<br>[docs](docs/features/12_node_policies.md) · [preuve](harness/demo/features/12_node_policies.py) |
| ![Runtime injection](docs/assets/feature-13-runtime-context.svg) | **Injection d'exécution et contexte**<br>Déclarez `runtime: Runtime` pour obtenir l'injection : `context` (coercé en duck par `context_schema`), `execution_info`, `store`, `stream_writer` ; plus `get_store()` / `get_stream_writer()`.<br>[docs](docs/features/13_runtime_context.md) · [preuve](harness/demo/features/13_runtime_context.py) |
| ![Store memory](docs/assets/feature-14-store.svg) | **Mémoire à long terme Store**<br>Mémoire clé-valeur avec espaces de noms : `InMemoryStore` / `SqliteStore` avec recherche, opérations par lots et TTL ; injectez via `compile(store=...)` et utilisez `runtime.store` / `get_store()`.<br>[docs](docs/features/14_store.md) · [preuve](harness/demo/features/14_store.py) |
| ![Async](docs/assets/feature-15-async.svg) | **Asynchrone partout**<br>Noyau asyncio natif : `ainvoke` / `astream` / `astream_events`, méthodes d'état asynchrones, fan-out asynchrone, délais d'expiration appliqués avec battement de cœur, `AsyncSqliteSaver` / `AsyncSqliteStore`.<br>[docs](docs/features/15_async.md) · [preuve](harness/demo/features/15_async.py) |
| ![Observability](docs/assets/feature-16-observability.svg) | **Observabilité**<br>Stockage local des traces / spans avec `TraceQuery` ; `invoke_model` / `invoke_tool` émettent des spans enfants OTel GenAI semconv ; `OtlpExporter` exporte vers Langfuse / Phoenix / OpenLIT.<br>[docs](docs/features/16_observability.md) · [preuve](harness/demo/features/16_observability.py) |
| ![Visualization](docs/assets/feature-17-visualization.svg) | **Visualisation de graphe**<br>`get_graph().draw_mermaid()` en texte pur, zéro sortie réseau ; `draw_mermaid_png()` rendu local réel (zéro dépendance) ; `xray` développe les sous-graphes ; les marqueurs metadata / defer / point d'arrêt sont rendus.<br>[docs](docs/features/17_visualization.md) · [preuve](harness/demo/features/17_visualization.py) |
| ![JSON exchange](docs/assets/feature-18-json-exchange.svg) | **Échange JSON**<br>Exportez le graphe vers un JSON modifiable convivial pour un éditeur (nœuds / arêtes / étiquettes conditionnelles / métadonnées) et reconstruisez-en un `StateGraph` — le protocole d'échange pour les outils IDE / RPA.<br>[docs](docs/features/18_json_exchange.md) · [preuve](harness/demo/features/18_json_exchange.py) |

## Démarrage rapide

```bash
# base install (zero third-party runtime dependencies)
pip install freegraph

# optional: OTLP gRPC export (the only named extra)
pip install "freegraph[otlp]"
```

Graphe minimal :

```python
from typing import TypedDict
from freegraph.graph import END, START, StateGraph

class State(TypedDict):
    value: int

def add_one(state: State) -> dict:
    return {"value": state.get("value", 0) + 1}

graph = StateGraph(State)
graph.add_node("add_one", add_one)
graph.add_edge(START, "add_one")
graph.add_edge("add_one", END)
print(graph.compile().invoke({"value": 0}))   # {'value': 1}
```

L'intégration complète (état / routage conditionnel / interruption-reprise / voyage dans le temps /
streaming / visualisation / trace / asynchrone) se trouve dans **[`docs/QuickStart.md`](docs/QuickStart.md)**.

## Documentation développeur

| Doc | Contenu |
|---|---|
| [`docs/OverView.md`](docs/OverView.md) | Aperçu du projet : positionnement / trois promesses / architecture en couches / carte des fonctionnalités / trois scénarios / limites |
| [`docs/QuickStart.md`](docs/QuickStart.md) | Démarrage rapide : installation → graphe minimal → état / routage / persistance / voyage dans le temps / streaming / asynchrone |
| [`docs/guides/agent-loop.md`](docs/guides/agent-loop.md) | Guide de développement de l'Agent Loop |
| [`docs/guides/rpa-tooling.md`](docs/guides/rpa-tooling.md) | Guide de développement des outils RPA visuels |
| [`docs/guides/workflow-ide.md`](docs/guides/workflow-ide.md) | Guide de développement de l'IDE de workflows visuels |
| [`docs/features/`](docs/README.md) | 19 documentations de fonctionnalités (en correspondance un-à-un avec les scripts de preuve et la table des fonctionnalités de `COMPAT.md`) |
| [`docs/schemas/`](docs/schemas/graph-exchange.md) | Schémas JSON documentés : échange de graphe / flux d'événements / historique d'état / interrogation de traces |

La documentation est en Markdown simple, destinée à être lue directement par les humains et les
assistants de codage IA (Claude Code / Codex / OpenCode / Cline …) ; index d'entrée à [`docs/README.md`](docs/README.md).

**La conception et les principes sont entièrement publics** : le dépôt contient aussi la charte du
projet, les rapports de recherche, la constitution du projet et toutes les spécifications (`specs/`),
ainsi que les scripts d'acceptation dans `harness/demo/` et les 19 scripts de preuve de
fonctionnalités dans `harness/demo/features/`.
**Le paquet distribué est propre** : le freegraph sur PyPI ne contient que le code de `src/freegraph/`
plus les métadonnées nécessaires (README / LICENSE / pyproject.toml) — les rapports, prompts, docs et
scripts d'acceptation ne sont jamais `import`és ; une porte de pureté le vérifie dans le pipeline de
publication.

## Attributs d'observabilité

> Les noms d'attributs suivent les conventions sémantiques OpenTelemetry GenAI (Apache-2.0) ; par défaut,
> seul l'**ensemble minimal** ci-dessous est écrit — les attributs de contenu (`gen_ai.input.messages` …)
> ne sont pas collectés.

| Niveau du span | Attributs écrits | Remarques |
|---|---|---|
| Nœud | **mappage vide** | l'identité du nœud réside dans les champs `name` / `node` |
| Modèle | `gen_ai.operation.name` (toujours `chat`) · `gen_ai.request.model` (si lisible) | source du nom du modèle : objet `model_name` → `model` ; omis s'il est illisible |
| Outil | `gen_ai.operation.name` (`execute_tool`) · `gen_ai.tool.name` (écrit même lorsqu'il est vide) · `gen_ai.tool.call.id` (lorsque l'appelant le fournit non vide) | format du nom : `execute_tool <tool.name>` |
| Commun | `error.type` (écrit uniquement en cas d'échec du modèle / de l'outil ; valeur `type(exc).__name__` / `_OTHER`) | les spans de nœud n'écrivent jamais `error.type`, même en cas d'échec |

> Nom du span de modèle : `chat <model>` (lorsqu'un nom de modèle lisible existe) ou `chat` ; nom du
> span de nœud = le nom interne du nœud. Le `gen_ai.system` obsolète n'est pas écrit ; un futur
> identifiant de fournisseur utiliserait uniquement `gen_ai.provider.name`.

## Export OTLP (optionnel `[otlp]`)

Installation : `pip install "freegraph[otlp]"`. Exporte le `Span` propre à freegraph en **OTLP standard**
vers un point de terminaison / exportateur **explicitement fourni par l'utilisateur** ; désactivé par
défaut, aucun point de terminaison par défaut, aucune variable d'environnement lue, et les échecs
d'export ne bloquent jamais l'exécution du graphe.

```python
from freegraph.observability import OtlpExporter

# endpoint mode (gRPC; local plaintext example)
exporter = OtlpExporter(endpoint="127.0.0.1:4317", insecure=True)
graph = builder.compile(tracer=exporter)

# exporter mode (e.g. the official HTTP exporter installed by the user)
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
exporter = OtlpExporter(exporter=OTLPSpanExporter(endpoint="http://127.0.0.1:4318/v1/traces"))
```

- `endpoint=` accepte uniquement `host:port` (pas de schéma d'URL) ; `insecure=False` utilise TLS par défaut.
- `headers` / `timeout` ne s'appliquent qu'au mode point de terminaison ; le mode exportateur laisse TLS / l'authentification à l'objet utilisateur.
- `[otlp]` n'embarque que l'implémentation officielle du protocole gRPC + le SDK OTel ; **aucun** méta-paquet `certifi` / exportateur HTTP.
- Trois exemples de backend : [`harness/examples/`](harness/examples/) (OpenLIT / Langfuse / Phoenix).

**Répartition des rôles / chevauchement** : freegraph couvre **le diagnostic local de l'exécution** (vues
du graphe, instantanés d'état, point de contrôle / voyage dans le temps, débogage interactif) ;
OpenLIT / Langfuse / Phoenix couvrent **la navigation / l'analyse / l'évaluation / la gestion de prompts
des traces externes** — le chevauchement est une **complémentarité par couches**, non un remplacement.
**Trois exemples côte à côte ; aucune recommandation par défaut.**

**Risque connu d'obsolescence** : l'ancien chemin d'OpenLIT `openlit.io/docs` renvoie une 404 ; la
documentation actuelle se trouve à `https://docs.openlit.io/latest/overview` (au 2026-11-24). Les
modifications d'API / de version des backends OTel peuvent invalider les exemples ; l'exportateur HTTP
est une **dépendance côté utilisateur** (sa fermeture inclut `certifi` (MPL-2.0), qui ne fait pas partie
de `[otlp]` de freegraph) ; Phoenix est sous Elastic-2.0 ⇒ **connectez-vous uniquement, n'intégrez jamais**.

## Sémantique d'exécution et limites connues

- **Valeur de retour d'`invoke()`** : l'ensemble des clés est égal à l'ensemble des clés ayant une
  valeur (les clés sans valeur sont omises, comme dans LangGraph en amont) et **peut être réinjecté
  sans risque** comme entrée du prochain `invoke()` ; les valeurs vides typées des clés de réducteur
  (`[]` / `0`) sont conservées telles quelles.
- **Persistance** : `MemorySaver` / `SqliteSaver` / `AsyncSqliteSaver` persistent / isolent / restaurent
  par `thread_id` ; `get_state` / `get_state_history` / `update_state` alimentent le voyage dans le temps
  et les bifurcations.
- **Limite de sérialisation de `SqliteSaver`** : JSON pur par défaut (aucune dépendance tierce ; objets non
  sérialisables ⇒ `TypeError` + écriture zéro) ; **sérialisation duck-typed générique** (`TypeCodec` +
  `with_registered_types` · incrément 2026-12-20) permet aux types **explicitement enregistrés** (p. ex. objets
  de messages Pydantic v2) d'effectuer un aller-retour sur le disque — les types enregistrés sont encodés via
  un wrapper discriminant `{"__type_codec__": …}` et reconstruits à la lecture par le `type_id` enregistré ;
  **le côté lecture doit enregistrer le même `type_id`** (sinon `ValueError` explicite), **les objets non
  enregistrés ⇒ toujours `TypeError` + écriture zéro**, et la désérialisation **ne consulte que le registre de
  l'instance (n'importe jamais / n'évalue jamais par chemin JSON)** ; orthogonal à `with_allowlist`, et
  `MemorySaver` (deepcopy) n'est pas affecté. Voir la ligne lisible par machine `SqliteSaver` dans `COMPAT.md`
  et la section d'incrément `specs/b15f1-*`.
- **Mémoire à long terme** : `compile(store=...)` + `InMemoryStore` / `SqliteStore` /
  `AsyncSqliteStore` ; les nœuds y accèdent via `Runtime.store` ou `get_store()`.
- **Streaming** : `stream()` prend en charge 7 modes ; `version="v2"` utilise l'enveloppe unifiée
  `{type, ns, data, ...}` (le mode values transporte aussi `interrupts`), chaque mode transporte
  `run_id` / `thread_id` ; `subgraphs=True` produit `(ns, event)` ; `stream_events()` renvoie un
  `GraphRunStream` (projection v3) ; **les écritures de points de contrôle n'ont lieu que lorsque
  `stream_mode` inclut `"checkpoints"`** (utilisez `invoke` / `ainvoke` pour une persistance faisant autorité).
- **Asynchrone partout** : `ainvoke` / `astream` / `astream_events` / méthodes d'état asynchrones /
  savers et stores asynchrones ; le délai d'expiration imposé (`NodeTimeoutError`) et le battement de
  cœur ne concernent que le chemin asynchrone (les graphes synchrones échouent explicitement).
- **Visualisation** : `draw_mermaid()` en texte et `draw_mermaid_png()` en rendu local réel sont tous
  deux sans sortie réseau ; `get_graph(xray=True)` développe les sous-graphes ; le frontal IDE interactif
  est hors périmètre (plan de données et points d'accroche uniquement).

## Capacité → positionnement de freegraph

> **freegraph est et restera un projet libre et open source (MIT) · aucune dépendance tierce à l'exécution · aucun niveau payant et aucun plan de commercialisation ou de monétisation.**
> Dans le tableau ci-dessous, la colonne « LangGraph Platform » désigne les capacités d'un **produit commercial tiers** (ses services exigent généralement un compte/un cloud) et n'est incluse qu'à titre de référence de comparaison, **sans rapport avec freegraph** ; la colonne de droite est le traitement local de freegraph (tout est gratuit). Le tableau reflète la charte du projet §3.2 (au **2026-11-01**) et est mis à jour à chaque changement de périmètre.

| Capacité | LangGraph Platform | freegraph v1 |
|---|---|---|
| Tracing / Monitoring / Evals / Datasets / Annotation Queue / Prompt Hub / Studio | ✅ | ❌ hors périmètre (territoire des plateformes d'évaluation) |
| Visualisation locale de la structure du graphe (mermaid) | ✅ | ✅ terminé (zéro sortie réseau ; noyau SVG/PNG intégré, véritable `draw_mermaid_png` local) |
| Enregistrement local des traces / thread / trajectoire | ✅ | ✅ terminé (stockage local) |
| Instantanés d'état + historique des points de contrôle + voyage dans le temps | ✅ | ✅ terminé |
| IDE interactif du moteur de graphe (vue interactive nœuds/arêtes + flux d'événements en direct) | ✅ | ❌ hors périmètre : pas de frontal IDE interactif (API appelables / flux d'événements / schémas documentés uniquement) |
| **Couche de capacités** de diagnostic local du moteur de graphe (vues mermaid + interrogation de traces + API de rejeu, sans code d'interface frontale) | ✅ | ✅ terminé (trio v1, couche de capacités d'abord) |
| Hébergement et mise à l'échelle du déploiement / Engine / Insights / Tuned Evaluators / export en masse | ✅ | ❌ jamais |
| Fleet / Sandboxes / LLM Gateway (gratuits mais avec sortie réseau) | ✅ | ❌ jamais |

## Dépendances

**Zéro dépendance pour l'installation de base** — `pip install freegraph` a des `dependencies` vides ;
Python minimum **3.11**. La **seule** dépendance optionnelle dans les métadonnées de distribution est
`[otlp]` (export OTLP gRPC, non installé par défaut) :

```bash
pip install freegraph          # site-packages contains only freegraph
pip install "freegraph[otlp]"  # optional: OTLP gRPC export
```

> Quatre autres extras optionnels (schéma d'état structuré / sérialisation des points de contrôle /
> noyau d'observabilité / rendu PNG) ont terminé leur prévalidation de licence dans le dépôt et seront
> évalués pour les métadonnées de distribution en v2.0 ; **aucun d'eux n'est requis par le noyau**.

## Développement et acceptation

> **La CI doit être verte avant fusion** — une matrice multiplateforme couvre toute la suite de tests et 10
> portes qualité (scripts sous `harness/scripts/gates/`).

```bash
uv venv --python 3.11
uv pip install --python .venv --group dev
uv pip install --python .venv -e .
uv run --no-project --python .venv python -m pytest tests/ -ra
uv run --no-project --python .venv python harness/scripts/gates/gate_G21_dependencies.py

# feature proof scripts (19 features · each emits an HTML report)
python harness/demo/features/run_all.py
# root acceptance scripts (graph kernel / agent loop / visualization / diagnostics)
python harness/demo/acceptance.py
```

- Inventaire des scripts de preuve de fonctionnalités et notes sur le rapport HTML : [`harness/demo/README.md`](harness/demo/README.md) ;
- enregistrements et éléments de preuve d'acceptation manuelle : `harness/verification/`.

## Matrice de compatibilité API

> La matrice de compatibilité **source unique de vérité** par symbole / par élément se trouve à la racine du dépôt
> dans [`COMPAT.md`](https://github.com/yangjiacheng1996/freegraph/blob/main/COMPAT.md).
> Ce README ne conserve **que** ce pointeur plus le tableau « Capacité → positionnement de freegraph », et
> jamais une seconde matrice complète.
>
> **L'intention de compatibilité est l'interopérabilité, pas l'affiliation** — freegraph n'a aucune affiliation,
> autorisation ni partenariat avec LangChain / LangGraph / LangSmith, et n'utilise aucune de leurs
> marques, logos, couleurs de marque ou textes officiels.
>
> `COMPAT.md` contient aussi : la **table des fonctionnalités** (capacité développeur ↔ script de preuve ↔
> doc développeur · 19 lignes un-à-un), le statut d'achèvement v1 et le registre de livraison, la table de couverture Q3,
> les lignes en aval, les preuves et sources, et les règles de maintenance.

License: MIT

![freegraph star history](docs/assets/star-history.svg)
