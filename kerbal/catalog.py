"""Display metadata from CKAN; CKAN itself resolves every proposed change."""
import hashlib
import json
from pathlib import Path
import re
import threading

from .files import ManagerError


def version_key(value):
    value = str(value)
    epoch, _, rest = value.partition(":")
    if not _ or not epoch.isdigit(): epoch, rest = "0", value
    return int(epoch), tuple((1, int(token)) if token.isdigit() else (0, token.lower()) for token in re.findall(r"\d+|[^\d]+", rest.lstrip("vV")))


def compatible(mod, game):
    def parts(value):
        if value in (None, "any"): return ()
        if not re.fullmatch(r"\d+(?:\.\d+){0,3}", str(value)): return None
        return tuple(map(int, str(value).split(".")))
    game = parts(game)
    if not game: return False
    exact, low, high = (parts(mod.get(k)) for k in ("ksp_version", "ksp_version_min", "ksp_version_max"))
    if any(v is None for v in (exact, low, high)): return False
    if exact and game[:len(exact)] != exact: return False
    if low and (game + (0,) * 4)[:4] < (low + (0,) * 4)[:4]: return False
    if high and (game + (0,) * 4)[:4] > (high + (99999,) * 4)[:4]: return False
    return True


def category(mod):
    tags = set(mod.get("tags", []))
    name = (mod.get("name", "") + " " + mod.get("abstract", "")).lower()
    if tags & {"graphics", "sound", "visual"} or any(x in name for x in ("waterfall", "scatterer", "parallax", "visual enhancement")): return "Visuals"
    if tags & {"parts", "crewed", "uncrewed", "propulsion", "resources"}: return "Parts"
    if tags & {"tech-tree", "career", "contracts", "science", "gameplay"}: return "Gameplay"
    return "Utilities"


# CurseForge's labels, mapped locally because CKAN does not publish CF categories.
BROWSE_CATEGORIES = {
    "Command and Control": {"control", "comms"},
    "Gameplay": {"career", "tech-tree", "combat", "first-person", "stock-inventory"},
    "Miscellaneous": {"graphics", "sound", "flags", "suits", "agency", "config", "library", "planet-pack"},
    "Parts Pack": {"parts"},
    "Physics": {"physics"},
    "Propulsion": {"propulsion"},
    "Resources": {"resources"},
    "Science": {"science"},
    "Ship Systems": {"crewed", "uncrewed", "control", "comms", "resources"},
    "Structural and Aerodynamic": {"aero", "structural"},
    "Sub-Assembly": {"subassembly"},
    "Twitch Integration": {"twitch"},
    "Utility and Navigation": {"information", "convenience", "editor", "app", "buildings"},
}


def browse_categories(mod):
    tags = set(mod.get("tags", []))
    # CKAN has no dedicated propulsion/aerodynamics/subassembly/Twitch tags.
    text = (mod.get("name", "") + " " + mod.get("abstract", "")).casefold()
    for tag, pattern in (("propulsion", r"\b(?:engine|engines|propulsion|thruster|thrusters)\b"),
                         ("aero", r"\b(?:aerodynamic|aerodynamics|structural)\b"),
                         ("subassembly", r"\bsub[ -]?assembl(?:y|ies)\b"), ("twitch", r"\btwitch\b")):
        if re.search(pattern, text): tags.add(tag)
    result = {name for name, members in BROWSE_CATEGORIES.items() if tags & members}
    return result or {"Miscellaneous"}


class Catalog:
    def __init__(self, file, media=None):
        self.file = Path(file)
        self.media = media
        self.lock = threading.RLock()
        self.signature = None
        self.modules = {}
        self.fingerprint = ""
        self.downloads = {}

    def load(self):
        with self.lock:
            if not self.file.is_file():
                raise ManagerError("No CKAN catalog is cached yet. Create a profile, then refresh the catalog.")
            stat = self.file.stat()
            signature = (stat.st_mtime_ns, stat.st_size)
            if signature != self.signature:
                raw = self.file.read_bytes()
                data = json.loads(raw)
                self.modules = {key: list(item.get("module_version", {}).values()) for key, item in data.get("available_modules", {}).items()}
                self.downloads = data.get("download_counts", {})
                self.fingerprint = hashlib.sha256(raw).hexdigest()
                self.signature = signature
        return self

    def versions(self, identifier):
        self.load()
        return sorted(self.modules.get(identifier, []), key=lambda m: version_key(m.get("version", "")), reverse=True)

    def metadata(self, identifier, version=None, game=None):
        choices = self.versions(identifier)
        if version is not None:
            return next((m for m in choices if str(m.get("version")) == str(version)), None)
        if game:
            return next((m for m in choices if compatible(m, game)), choices[0] if choices else None)
        return choices[0] if choices else None

    def summary(self, mod, game):
        author = mod.get("author", [])
        author = [author] if isinstance(author, str) else author
        resources = mod.get("resources", {})
        return {"media": self.media.summary(mod["identifier"]) if self.media else None, "id": mod["identifier"], "name": mod.get("name", mod["identifier"]), "author": ", ".join(author), "version": str(mod["version"]), "description": mod.get("abstract", ""), "detail": mod.get("description", mod.get("abstract", "")), "category": category(mod), "tags": mod.get("tags", []), "size": mod.get("download_size", 0), "installSize": mod.get("install_size", 0), "license": mod.get("license", "Unspecified"), "compatible": compatible(mod, game), "gameMin": mod.get("ksp_version_min", mod.get("ksp_version", "Any")), "gameMax": mod.get("ksp_version_max", mod.get("ksp_version", "Any")), "released": mod.get("release_date"), "depends": mod.get("depends", []), "conflicts": mod.get("conflicts", []), "recommends": mod.get("recommends", []), "resources": {k: v for k, v in resources.items() if isinstance(v, str) and v.startswith("https://")}, "kind": mod.get("kind", "package"), "downloads": self.downloads.get(mod["identifier"], 0)}

    def filter_options(self, game=None):
        self.load()
        return {"categories": list(BROWSE_CATEGORIES), "categorySource": "CKAN tags and descriptions"}

    def search(self, game, query="", selected="All mods", only_compatible=True, offset=0, limit=36, collection="all", categories=()):
        if collection not in ("all", "popular"): raise ManagerError("Unknown catalog collection.")
        if len(categories) > len(BROWSE_CATEGORIES) or any(c not in BROWSE_CATEGORIES for c in categories):
            raise ManagerError("Unknown mod category.")
        self.load()
        result = []
        query = query.casefold().strip()
        for identifier in list(self.modules):
            mod = self.metadata(identifier, game=game)
            if not mod or mod.get("kind") == "dlc": continue
            if collection == "popular":
                project = self.media.by_mod.get(identifier) if self.media else None
                if not project or project["primary"] != identifier: continue
            if only_compatible and not compatible(mod, game): continue
            if selected != "All mods" and category(mod) != selected: continue
            if categories and not browse_categories(mod).intersection(categories): continue
            author = mod.get("author", [])
            text = " ".join(str(x) for x in (identifier, mod.get("name", ""), mod.get("abstract", ""), author)).casefold()
            if query and query not in text: continue
            result.append(self.summary(mod, game))
        if collection == "popular": result.sort(key=lambda m: m["media"]["rank"])
        else: result.sort(key=lambda m: (-int(m.get("downloads") or 0), m["name"].casefold()))
        return {"items": result[offset:offset+limit], "total": len(result), "offset": offset, "limit": limit, "catalogTotal": len(self.modules), "updated": self.file.stat().st_mtime, "source": "CKAN KSP-default", "collection": collection, "curatedTotal": len(self.media.projects) if self.media else 0}

    def detail(self, identifier, game, version=None):
        mod = self.metadata(identifier, game=game, version=version)
        if not mod: raise ManagerError("That mod is not present in the current CKAN catalog.")
        result = self.summary(mod, game)
        result["versions"] = [{"version": str(m["version"]), "compatible": compatible(m, game), "released": m.get("release_date"), "size": m.get("download_size", 0)} for m in self.versions(identifier)]
        return result
