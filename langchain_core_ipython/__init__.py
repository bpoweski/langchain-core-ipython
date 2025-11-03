from langchain_core.documents import Document
from typing import List

from .document_display import DocumentDisplay
from .document_viewer import DocumentListDisplay, DocumentViewer
from .trace_viewer import NotebookRenderHandler, WidgetRenderHandler
from .trace_recorder import (
    BaseEventHandler,
    TraceRecorder,
    Trace,
    CallbackEvent,
    BaseEvent,
    ChainStartEvent,
    ChainEndEvent,
    ChainErrorEvent,
    LLMStartEvent,
    LLMEndEvent,
    LLMErrorEvent,
    ToolStartEvent,
    ToolEndEvent,
    ToolErrorEvent,
    EventType,
)


__all__ = [
    "DocumentDisplay",
    "DocumentViewer",
    "DocumentListDisplay",
    "NotebookRenderHandler",
    "WidgetRenderHandler",
    "BaseEventHandler",
    "TraceRecorder",
    "Trace",
    "CallbackEvent",
    "BaseEvent",
    "ChainStartEvent",
    "ChainEndEvent",
    "ChainErrorEvent",
    "LLMStartEvent",
    "LLMEndEvent",
    "LLMErrorEvent",
    "ToolStartEvent",
    "ToolEndEvent",
    "ToolErrorEvent",
    "EventType",
    "register_document_display",
]


def register_document_display(list_viewer_height: int = 400, metadata_expanded: bool = False):
    def _document_repr_html_(self):
        return DocumentDisplay(self, metadata_expanded=metadata_expanded)._repr_html_()

    Document._repr_html_ = _document_repr_html_

    try:
        from IPython import get_ipython

        ip = get_ipython()
        if ip is not None:
            original_display_hook = ip.display_formatter.format

            def custom_display_hook(obj, include=None, exclude=None):
                if isinstance(obj, list) and len(obj) > 0 and all(isinstance(doc, Document) for doc in obj):
                    from IPython.display import display
                    display(DocumentListDisplay(obj, height=list_viewer_height, metadata_expanded=metadata_expanded))
                    return ({}, {})
                return original_display_hook(obj, include=include, exclude=exclude)

            ip.display_formatter.format = custom_display_hook
    except (ImportError, AttributeError):
        print("Error registering document display. Please ensure IPython is installed.")
        pass
