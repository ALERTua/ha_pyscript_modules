from homeassistant.helpers import issue_registry
from imports_base import *


class Repair:
    """An issue of Settings > Repairs."""

    def __init__(self, domain: str, issue_id: str):
        self.domain = domain
        self.issue_id = issue_id

    @pyscript_compile
    def __repr__(self):
        return f"Repair: {self.domain}.{self.issue_id}"

    def ha_issue(self) -> issue_registry.IssueEntry | None:
        registry = issue_registry.async_get(hass)  # ty: ignore[unresolved-reference]
        return registry.async_get_issue(self.domain, self.issue_id)

    def exists(self):
        return self.ha_issue() is not None

    def ignored(self):
        issue = self.ha_issue()
        if issue is not None:
            return issue.dismissed_version is not None

    def ignore(self, ignore: bool = True):
        # HA raises KeyError for an issue that does not exist.
        if not self.exists():
            return
        issue_registry.async_ignore_issue(hass, self.domain, self.issue_id, ignore)  # ty: ignore[unresolved-reference]

    def delete(self):
        issue_registry.async_delete_issue(hass, self.domain, self.issue_id)  # ty: ignore[unresolved-reference]

    def translation_key(self):
        issue = self.ha_issue()
        if issue is not None:
            return issue.translation_key

    def placeholders(self) -> dict:
        issue = self.ha_issue()
        if issue is None:
            return {}
        return issue.translation_placeholders or {}
