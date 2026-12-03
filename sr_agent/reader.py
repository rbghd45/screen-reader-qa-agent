"""스크린리더 시뮬레이터

브라우저가 계산한 접근성 트리(Chrome DevTools Protocol)를 그대로 읽어서
TalkBack/센스리더처럼 "한 칸씩 넘기며 읽고, 두 번 탭해서 누르는" 사용자를 흉내 낸다.

- 화면 좌표, CSS 선택자, 픽셀은 쓰지 않는다. 들리는 것만으로 움직인다.
- 읽는 순서와 이름, 역할, 상태는 브라우저가 실제 스크린리더에 넘기는 값과 같다.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from playwright.sync_api import Page

# 역할을 한국어 스크린리더 말투로
ROLE_KO = {
    "button": "버튼",
    "link": "링크",
    "textbox": "편집창",
    "searchbox": "검색 편집창",
    "combobox": "콤보 상자",
    "checkbox": "체크박스",
    "radio": "라디오 버튼",
    "heading": "제목",
    "dialog": "대화상자",
    "image": "이미지",
}
CONTROLS = {"button", "link", "textbox", "searchbox", "combobox", "checkbox", "radio"}
# 이 역할 안쪽 글자는 부모가 이미 읽어 주므로 따로 읽지 않는다
NAME_FROM_CONTENT = CONTROLS | {"heading", "LabelText", "option", "MenuListPopup", "image"}
# 기호를 읽는 방식 (실제 스크린리더도 기호를 이름으로 읽는다)
# 따로 멈추지 않는 노드: 라벨은 연결된 입력창이 함께 읽고, 닫힌 콤보 상자의 항목은 스와이프로 들어가지 않는다
SILENT = {"LabelText", "MenuListPopup", "option"}
SYMBOLS = {"☆": "흰 별", "★": "검은 별", "×": "곱하기"}


@dataclass
class Item:
    node_id: int
    role: str
    name: str
    props: dict = field(default_factory=dict)

    @property
    def is_control(self) -> bool:
        return self.role in CONTROLS

    @property
    def unlabeled(self) -> bool:
        return self.is_control and not self.name.strip()

    def speech(self) -> str:
        name = SYMBOLS.get(self.name.strip(), self.name.strip())
        if self.role == "StaticText":
            return name
        role = ROLE_KO.get(self.role, self.role)
        if self.role == "heading":
            role = f"제목 {self.props.get('level', '')}".strip()
        parts = [p for p in (name, role) if p]
        if self.role == "checkbox":
            parts.append("선택됨" if self.props.get("checked") == "true" else "선택 안 됨")
        if self.props.get("pressed") in ("true", "false"):
            parts.append("켜짐" if self.props["pressed"] == "true" else "꺼짐")
        if self.props.get("disabled") is True:
            parts.append("사용 불가")
        return ", ".join(parts)


class ScreenReader:
    def __init__(self, page: Page):
        self.page = page
        self.cdp = page.context.new_cdp_session(page)
        self.cdp.send("DOM.enable")
        self.cdp.send("Accessibility.enable")
        self.cursor: int | None = None  # 지금 읽고 있는 노드 (backendDOMNodeId)

    # ---------- 트리 읽기 ----------
    def items(self) -> list[Item]:
        nodes = self.cdp.send("Accessibility.getFullAXTree")["nodes"]
        by_id = {n["nodeId"]: n for n in nodes}
        root = next(n for n in nodes if n.get("role", {}).get("value") == "RootWebArea")
        out: list[Item] = []

        def walk(node, inside_named: bool):
            role = node.get("role", {}).get("value", "")
            ignored = node.get("ignored", False)
            props = {p["name"]: p["value"].get("value") for p in node.get("properties", [])}
            name = node.get("name", {}).get("value", "") or ""
            backend = node.get("backendDOMNodeId")
            if not ignored and backend:
                if role in SILENT:
                    pass
                elif role in NAME_FROM_CONTENT or role == "dialog":
                    out.append(Item(backend, role, name, props))
                elif role == "StaticText" and not inside_named and name.strip():
                    out.append(Item(backend, role, name, props))
            child_inside = inside_named or (not ignored and role in NAME_FROM_CONTENT)
            for cid in node.get("childIds", []):
                if cid in by_id:
                    walk(by_id[cid], child_inside)

        walk(root, False)
        return out

    def find(self, node_id: int | None) -> Item | None:
        return next((i for i in self.items() if i.node_id == node_id), None)

    def focused_node(self) -> int | None:
        """키보드 포커스가 있는 노드. 문서 맨 처음(body)이면 None."""
        obj = self.cdp.send(
            "Runtime.evaluate",
            {"expression": "document.activeElement === document.body ? null : document.activeElement"},
        )["result"]
        if obj.get("subtype") == "null" or "objectId" not in obj:
            return None
        return self.cdp.send("DOM.describeNode", {"objectId": obj["objectId"]})["node"]["backendNodeId"]

    def live_text(self) -> str:
        """aria-live/alert/status 영역에 지금 들어 있는 글자 (변화가 생기면 스크린리더가 읽는다)."""
        return self.page.evaluate(
            """() => [...document.querySelectorAll('[aria-live],[role=alert],[role=status]')]
                 .filter(e => !e.hidden).map(e => e.innerText.trim()).filter(Boolean).join(' / ')"""
        )

    # ---------- 제스처 ----------
    def swipe_next(self) -> tuple[Item | None, bool]:
        """오른쪽으로 쓸기: 다음 항목으로 이동. (항목, 처음으로 되돌아갔는지)"""
        items = self.items()
        ids = [i.node_id for i in items]
        if self.cursor in ids:
            idx = ids.index(self.cursor) + 1
            wrapped = idx >= len(items)
            idx = idx % len(items)
        else:
            idx, wrapped = 0, False
        self.cursor = items[idx].node_id
        return items[idx], wrapped

    def _object(self, node_id: int) -> str:
        return self.cdp.send("DOM.resolveNode", {"backendNodeId": node_id})["object"]["objectId"]

    def double_tap(self) -> None:
        """두 번 탭: 지금 항목을 누른다. 버튼/링크/체크박스가 아니면 스크린리더도 누를 수 없다."""
        self.cdp.send(
            "Runtime.callFunctionOn",
            {"objectId": self._object(self.cursor), "functionDeclaration": "function(){ this.focus(); this.click(); }"},
        )

    def type_text(self, text: str) -> None:
        self.cdp.send(
            "Runtime.callFunctionOn",
            {"objectId": self._object(self.cursor), "functionDeclaration": "function(){ this.focus(); }"},
        )
        self.page.keyboard.insert_text(text)
