import json
from pathlib import Path
from typing import Dict, Optional, List
from app.models import Draft


class DraftStore:
    def __init__(self, path: str = ".repo_agent_drafts.json") -> None:
        self.path = Path(path)
        if not self.path.exists():
            self.path.write_text(json.dumps({"drafts": []}, indent=2), encoding="utf-8")

    def _load(self) -> Dict:
        return json.loads(self.path.read_text(encoding="utf-8"))

    def _save(self, data: Dict) -> None:
        self.path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def add(self, draft: Draft) -> Draft:
        data = self._load()
        data["drafts"].append(draft.to_dict())
        self._save(data)
        return draft

    def list(self) -> List[Dict]:
        return self._load()["drafts"]

    def get(self, draft_id: str) -> Optional[Dict]:
        for d in self.list():
            if d["draft_id"] == draft_id:
                return d
        return None

    def update(self, draft_id: str, **fields) -> Optional[Dict]:
        data = self._load()
        for i, d in enumerate(data["drafts"]):
            if d["draft_id"] == draft_id:
                d.update(fields)
                data["drafts"][i] = d
                self._save(data)
                return d
        return None

    def latest(self) -> Optional[Dict]:
        drafts = self.list()
        return drafts[-1] if drafts else None