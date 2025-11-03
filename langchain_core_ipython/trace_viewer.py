import asyncio
import time
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

import ipywidgets as iw
from IPython.display import display
from pydantic import BaseModel

from .trace_recorder import (
    BaseEventHandler,
    CallbackEvent,
    ChainStartEvent,
    ChainEndEvent,
    ChainErrorEvent,
    LLMStartEvent,
    LLMEndEvent,
    LLMErrorEvent,
    ToolStartEvent,
    ToolEndEvent,
    ToolErrorEvent,
    Trace,
)

ASSETS_DIR = Path(__file__).parent / "assets"

def load_svg_icon(name: str) -> str:
    svg_path = ASSETS_DIR / f"{name}.svg"
    if svg_path.exists():
        return svg_path.read_text()
    return "?"


class IconStyle(BaseModel):
    svg: str
    bg_color: str
    color: str


class IconType(Enum):
    CHAIN = IconStyle(
        svg=load_svg_icon("chain"),
        bg_color="#3b82f6",
        color="#ffffff"
    )
    LLM = IconStyle(
        svg=load_svg_icon("llm"),
        bg_color="#f97316",
        color="#ffffff"
    )
    TOOL = IconStyle(
        svg=load_svg_icon("tool"),
        bg_color="#10b981",
        color="#ffffff"
    )
    PROMPT = IconStyle(
        svg=load_svg_icon("prompt"),
        bg_color="#8b5cf6",
        color="#ffffff"
    )
    PARSER = IconStyle(
        svg=load_svg_icon("parser"),
        bg_color="#6b7280",
        color="#ffffff"
    )
    SEQUENCE = IconStyle(
        svg=load_svg_icon("sequence"),
        bg_color="#3b82f6",
        color="#ffffff"
    )
    ERROR = IconStyle(
        svg="❌",
        bg_color="#ef4444",
        color="#ffffff"
    )
    RUNNING = IconStyle(
        svg="🔄",
        bg_color="#94a3b8",
        color="#ffffff"
    )

    @property
    def style(self) -> IconStyle:
        return self.value


def create_run_label(
    name: str,
    status: str,
    icon_type: IconType,
    duration: Optional[float] = None,
    metadata: Optional[str] = None,
    token_count: Optional[int] = None,
    is_expanded: bool = True,
    widget_id: Optional[str] = None
) -> iw.HTML:
    duration_str = ""
    if duration is not None:
        if duration < 1:
            duration_str = f'<span style="color: #666; font-size: 12px; margin-left: 8px;">{duration*1000:.0f}ms</span>'
        else:
            duration_str = f'<span style="color: #666; font-size: 12px; margin-left: 8px;">{duration:.2f}s</span>'

    token_str = ""
    if token_count is not None:
        token_str = f'<span style="color: #666; font-size: 12px; margin-left: 4px;">🔢 {token_count:,}</span>'

    metadata_str = ""
    if metadata:
        metadata_str = f'<span style="color: #888; font-size: 11px; margin-left: 8px;">{metadata}</span>'

    bg_color = "#e3f2fd" if status == "running" else "#ffffff"
    border_color = "#2196F3" if status == "running" else "#e0e0e0"
    expand_icon = "▼" if is_expanded else "▶"

    icon_style = icon_type.style
    icon_html = icon_style.svg if icon_style.svg.startswith("<svg") else f'<span style="font-size: 12px;">{icon_style.svg}</span>'

    html = f"""
    <div style="
        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        font-size: 13px;
        padding: 8px 12px;
        margin: 2px 0;
        background-color: {bg_color};
        border-radius: 4px;
        border-left: 3px solid {border_color};
        display: flex;
        align-items: center;
        cursor: pointer;
        transition: background-color 0.15s;
        user-select: none;
    " onmouseover="this.style.backgroundColor='#f5f5f5'" onmouseout="this.style.backgroundColor='{bg_color}'">
        <span style="color: #999; margin-right: 6px; font-size: 10px; width: 12px;">{expand_icon}</span>
        <span style="
            margin-right: 8px;
            display: flex;
            align-items: center;
            justify-content: center;
            width: 20px;
            height: 20px;
            min-width: 20px;
            min-height: 20px;
            background-color: {icon_style.bg_color};
            color: {icon_style.color};
            border-radius: 4px;
            padding: 2px;
        ">{icon_html}</span>
        <span style="color: #333; font-weight: 500; flex-grow: 1;">{name}</span>
        {metadata_str}
        {duration_str}
        {token_str}
    </div>
    """
    return iw.HTML(html)


@dataclass
class Span:
    name: str
    run_id: str
    parent_id: Optional[str]
    status: str = "running"
    start_time: float = field(default_factory=time.time)
    metadata: Optional[str] = None
    token_count: Optional[int] = None
    is_expanded: bool = True
    icon_type: Optional[IconType] = None

    header_widget: iw.Widget = field(default_factory=iw.Box)
    children_container: iw.Widget = field(default_factory=lambda: iw.VBox(
        layout=iw.Layout(margin="0 0 0 24px", padding="0")
    ))
    output_widget: iw.Widget = field(default_factory=iw.Output)
    container: iw.Widget = field(default_factory=lambda: iw.VBox(
        layout=iw.Layout(padding="0", margin="0")
    ))

    def __post_init__(self):
        self.update_header()
        self._update_visibility()

    def _on_toggle(self, _):
        self.is_expanded = not self.is_expanded
        self.update_header(is_final=self.status in ["success", "error"])
        self._update_visibility()

    def _update_visibility(self):
        if self.is_expanded:
            self.container.children = [self.header_widget, self.children_container, self.output_widget]
        else:
            self.container.children = [self.header_widget]

    def update_header(self, icon_type: Optional[IconType] = None, is_final: bool = False):
        if icon_type is not None:
            self.icon_type = icon_type

        if self.icon_type is None:
            self.icon_type = IconType.RUNNING

        duration = None
        if is_final:
            duration = time.time() - self.start_time

        label = create_run_label(
            self.name,
            self.status,
            self.icon_type,
            duration=duration,
            metadata=self.metadata,
            token_count=self.token_count,
            is_expanded=self.is_expanded,
            widget_id=f"run_{self.run_id}"
        )

        self.header_widget.children = [label]


class NotebookRenderHandler(BaseEventHandler):
    def __init__(self):
        super().__init__()
        self.runs: Dict[str, Span] = {}
        self.lock = asyncio.Lock()
        self.root_container = iw.VBox(layout=iw.Layout(
            padding="10px",
            border="1px solid #e0e0e0",
            border_radius="6px"
        ))

    def __enter__(self):
        display(self.root_container)
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        pass

    async def _get_parent_container(self, parent_run_id: Optional[str]) -> iw.Widget:
        if parent_run_id:
            async with self.lock:
                parent_run = self.runs.get(parent_run_id)
            if parent_run:
                return parent_run.children_container
        return self.root_container

    async def _start_run(
        self,
        run_id: str,
        parent_run_id: Optional[str],
        display_name: str,
        metadata: Optional[str] = None,
    ):
        run_widget = Span(
            name=display_name,
            run_id=run_id,
            parent_id=parent_run_id,
            metadata=metadata
        )

        async with self.lock:
            self.runs[run_id] = run_widget

        parent_container = await self._get_parent_container(parent_run_id)
        parent_container.children += (run_widget.container,)

    async def _end_run(self, run_id: str, icon_type: IconType, error: Optional[str] = None, token_count: Optional[int] = None):
        async with self.lock:
            run_widget = self.runs.get(run_id)
            if not run_widget:
                return

        run_widget.status = "error" if error else "success"
        run_widget.token_count = token_count
        run_widget.update_header(icon_type=IconType.ERROR if error else icon_type, is_final=True)

    async def handle_event(self, event: CallbackEvent) -> None:
        match event.event:
            case ChainStartEvent():
                name = event.event.serialized.get("name", "Chain") if event.event.serialized else "Chain"
                await self._start_run(event.run_id, event.parent_run_id, display_name=name)

            case ChainEndEvent():
                await self._end_run(event.run_id, icon_type=IconType.CHAIN)

            case ChainErrorEvent():
                await self._end_run(event.run_id, icon_type=IconType.CHAIN, error=event.event.error)

            case LLMStartEvent():
                name = event.event.serialized.get("name", "LLM") if event.event.serialized else "LLM"
                model_metadata = None
                if event.event.metadata and "ls_model_name" in event.event.metadata:
                    model_metadata = event.event.metadata["ls_model_name"]
                elif event.event.serialized:
                    model_metadata = event.event.serialized.get("id", [None])[-1] if isinstance(event.event.serialized.get("id"), list) else None

                await self._start_run(event.run_id, event.parent_run_id, display_name=name, metadata=model_metadata)

            case LLMEndEvent():
                token_count = None
                if event.event.response and "llm_output" in event.event.response:
                    llm_output = event.event.response["llm_output"]
                    if llm_output and "token_usage" in llm_output:
                        token_count = llm_output["token_usage"].get("total_tokens")

                await self._end_run(event.run_id, icon_type=IconType.LLM, token_count=token_count)

            case LLMErrorEvent():
                await self._end_run(event.run_id, icon_type=IconType.LLM, error=event.event.error)

            case ToolStartEvent():
                name = event.event.serialized.get("name", "Tool") if event.event.serialized else "Tool"
                await self._start_run(event.run_id, event.parent_run_id, display_name=name)

            case ToolEndEvent():
                await self._end_run(event.run_id, icon_type=IconType.TOOL)

            case ToolErrorEvent():
                await self._end_run(event.run_id, icon_type=IconType.TOOL, error=event.event.error)

    async def replay(self, trace: Trace) -> None:
        """Replay a recorded trace through the renderer."""
        for event in trace.events:
            await self.handle_event(event)
