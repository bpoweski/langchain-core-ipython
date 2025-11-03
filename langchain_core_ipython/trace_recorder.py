import time
import json
from typing import Any, Dict, List, Optional, Union
from pathlib import Path
from uuid import UUID
from abc import ABC, abstractmethod

from pydantic import BaseModel, Field, field_validator
from langchain_core.callbacks import AsyncCallbackHandler
from langchain_core.outputs import LLMResult


class BaseEvent(BaseModel):
    run_id: str = Field(description="From handler (UUID converted to string)")
    parent_run_id: Optional[str] = Field(default=None, description="From handler (UUID converted to string)")
    tags: Optional[List[str]] = Field(default=None, description="From handler")
    kwargs: Dict[str, Any] = Field(default_factory=dict, description="From handler (additional keyword arguments)")

    @field_validator('run_id', 'parent_run_id', mode='before')
    @classmethod
    def convert_uuid_to_str(cls, v):
        if v is None:
            return v
        if isinstance(v, UUID):
            return str(v)
        return v


class ChainStartEvent(BaseEvent):
    inputs: Any = Field(description="From handler (any type)")
    serialized: Optional[Dict[str, Any]] = Field(default=None, description="From handler")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="From handler")


class ChainEndEvent(BaseEvent):
    outputs: Any = Field(description="From handler (any type)")


class ChainErrorEvent(BaseEvent):
    error: str = Field(description="From handler (exception converted to string)")


class LLMStartEvent(BaseEvent):
    inputs: Dict[str, Any] = Field(description="From handler (prompts wrapped in dict)")
    serialized: Optional[Dict[str, Any]] = Field(default=None, description="From handler")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="From handler")


class LLMEndEvent(BaseEvent):
    response: Dict[str, Any] = Field(description="From handler (LLMResult.model_dump())")


class LLMErrorEvent(BaseEvent):
    error: str = Field(description="From handler (exception converted to string)")


class ToolStartEvent(BaseEvent):
    inputs: Dict[str, Any] = Field(description="From handler (input_str + optional inputs merged)")
    serialized: Optional[Dict[str, Any]] = Field(default=None, description="From handler")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="From handler")


class ToolEndEvent(BaseEvent):
    output: str = Field(description="From handler (output argument converted to string)")


class ToolErrorEvent(BaseEvent):
    error: str = Field(description="From handler (exception converted to string)")


EventType = Union[
    ChainStartEvent,
    ChainEndEvent,
    ChainErrorEvent,
    LLMStartEvent,
    LLMEndEvent,
    LLMErrorEvent,
    ToolStartEvent,
    ToolEndEvent,
    ToolErrorEvent,
]


EVENT_TYPE_MAP = {
    "ChainStartEvent": ChainStartEvent,
    "ChainEndEvent": ChainEndEvent,
    "ChainErrorEvent": ChainErrorEvent,
    "LLMStartEvent": LLMStartEvent,
    "LLMEndEvent": LLMEndEvent,
    "LLMErrorEvent": LLMErrorEvent,
    "ToolStartEvent": ToolStartEvent,
    "ToolEndEvent": ToolEndEvent,
    "ToolErrorEvent": ToolErrorEvent,
}


class CallbackEvent(BaseModel):
    timestamp: float = Field(description="Generated: When this event was recorded")
    event: EventType = Field(description="The actual event data from handler")

    @property
    def run_id(self) -> str:
        """Convenience property to access run_id from the event."""
        return self.event.run_id

    @property
    def parent_run_id(self) -> Optional[str]:
        """Convenience property to access parent_run_id from the event."""
        return self.event.parent_run_id

    def model_dump(self, **kwargs) -> Dict[str, Any]:
        """Override to include event type discriminator for deserialization."""
        result = super().model_dump(**kwargs)
        result["event_type"] = self.event.__class__.__name__
        return result

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CallbackEvent":
        """Deserialize a CallbackEvent from a dictionary, preserving event types."""
        event_type_name = data.get("event_type")
        event_data = data["event"]

        if event_type_name and event_type_name in EVENT_TYPE_MAP:
            event_class = EVENT_TYPE_MAP[event_type_name]
            event = event_class(**event_data)
        else:
            if "inputs" in event_data:
                if "prompts" in event_data.get("inputs", {}):
                    event = LLMStartEvent(**event_data)
                elif "input_str" in event_data.get("inputs", {}):
                    event = ToolStartEvent(**event_data)
                else:
                    event = ChainStartEvent(**event_data)
            elif "outputs" in event_data:
                event = ChainEndEvent(**event_data)
            elif "response" in event_data:
                event = LLMEndEvent(**event_data)
            elif "output" in event_data:
                event = ToolEndEvent(**event_data)
            elif "error" in event_data:
                event = ChainErrorEvent(**event_data)
            else:
                raise ValueError(f"Unknown event type: {event_data}")

        return cls(timestamp=data["timestamp"], event=event)


class Trace:
    def __init__(self):
        self._events: List[Dict[str, Any]] = []
        self.start_time = time.time()
        self.end_time: Optional[float] = None

    def add_event(self, event: Dict[str, Any]):
        self._events.append(event)

    def finalize(self):
        self.end_time = time.time()

    @property
    def duration(self) -> Optional[float]:
        if self.end_time:
            return self.end_time - self.start_time
        return None

    @property
    def events(self) -> List[CallbackEvent]:
        """Return events as strongly-typed CallbackEvent objects."""
        return [CallbackEvent.from_dict(event) for event in self._events]

    @property
    def events_raw(self) -> List[Dict[str, Any]]:
        """Return raw event dictionaries for serialization."""
        return self._events

    def to_dict(self) -> Dict[str, Any]:
        return {
            "events": self._events,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "duration": self.duration
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Trace":
        trace = cls()
        trace._events = data["events"]
        trace.start_time = data["start_time"]
        trace.end_time = data.get("end_time")
        return trace

    def save(self, filepath: Union[str, Path]):
        filepath = Path(filepath)
        with open(filepath, "w") as f:
            json.dump(self.to_dict(), f, indent=2)

    @classmethod
    def load(cls, filepath: Union[str, Path]) -> "Trace":
        filepath = Path(filepath)
        with open(filepath, "r") as f:
            data = json.load(f)
        return cls.from_dict(data)

    def get_root_runs(self) -> List[CallbackEvent]:
        """Get all root run events (events with no parent)."""
        return [
            event for event in self.events
            if event.parent_run_id is None
        ]

    def get_children(self, run_id: str) -> List[CallbackEvent]:
        """Get all child events for a given run_id."""
        return [
            event for event in self.events
            if event.parent_run_id == run_id
        ]

    def get_run_events(self, run_id: str) -> List[CallbackEvent]:
        """Get all events for a specific run_id."""
        return [
            event for event in self.events
            if event.run_id == run_id
        ]

    def get_run_duration(self, run_id: str) -> Optional[float]:
        """Calculate duration for a specific run."""
        events = self.get_run_events(run_id)
        if len(events) < 2:
            return None

        if events:
            return events[-1].timestamp - events[0].timestamp
        return None


class BaseEventHandler(AsyncCallbackHandler, ABC):
    """Base class for event handlers that work with Pydantic models."""

    @staticmethod
    def _serialize_value(value: Any) -> Any:
        """Serialize a value to make it JSON-compatible."""
        if value is None or isinstance(value, (str, int, float, bool)):
            return value
        if isinstance(value, dict):
            return {k: BaseEventHandler._serialize_value(v) for k, v in value.items()}
        if isinstance(value, (list, tuple)):
            return [BaseEventHandler._serialize_value(item) for item in value]
        if hasattr(value, 'model_dump'):
            return value.model_dump()
        if hasattr(value, 'dict'):
            return value.dict()
        return str(value)

    @abstractmethod
    async def handle_event(self, event: CallbackEvent) -> None:
        """Handle a callback event. Subclasses must implement this."""
        pass

    async def on_chain_start(
        self,
        serialized: Dict[str, Any],
        inputs: Dict[str, Any],
        *,
        run_id: UUID,
        parent_run_id: Optional[UUID] = None,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> None:
        await self.handle_event(CallbackEvent(
            timestamp=time.time(),
            event=ChainStartEvent(
                run_id=run_id,
                parent_run_id=parent_run_id,
                tags=tags,
                kwargs=kwargs,
                inputs=self._serialize_value(inputs),
                serialized=serialized,
                metadata=metadata
            )
        ))

    async def on_chain_end(
        self,
        outputs: Dict[str, Any],
        *,
        run_id: UUID,
        parent_run_id: Optional[UUID] = None,
        tags: Optional[List[str]] = None,
        **kwargs: Any,
    ) -> None:
        await self.handle_event(CallbackEvent(
            timestamp=time.time(),
            event=ChainEndEvent(
                run_id=run_id,
                parent_run_id=parent_run_id,
                tags=tags,
                kwargs=kwargs,
                outputs=self._serialize_value(outputs)
            )
        ))

    async def on_chain_error(
        self,
        error: BaseException,
        *,
        run_id: UUID,
        parent_run_id: Optional[UUID] = None,
        tags: Optional[List[str]] = None,
        **kwargs: Any,
    ) -> None:
        await self.handle_event(CallbackEvent(
            timestamp=time.time(),
            event=ChainErrorEvent(
                run_id=run_id,
                parent_run_id=parent_run_id,
                tags=tags,
                kwargs=kwargs,
                error=str(error)
            )
        ))

    async def on_llm_start(
        self,
        serialized: Dict[str, Any],
        prompts: List[str],
        *,
        run_id: UUID,
        parent_run_id: Optional[UUID] = None,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> None:
        await self.handle_event(CallbackEvent(
            timestamp=time.time(),
            event=LLMStartEvent(
                run_id=run_id,
                parent_run_id=parent_run_id,
                tags=tags,
                kwargs=kwargs,
                inputs={"prompts": prompts},
                serialized=serialized,
                metadata=metadata
            )
        ))

    async def on_llm_end(
        self,
        response: LLMResult,
        *,
        run_id: UUID,
        parent_run_id: Optional[UUID] = None,
        tags: Optional[List[str]] = None,
        **kwargs: Any,
    ) -> None:
        await self.handle_event(CallbackEvent(
            timestamp=time.time(),
            event=LLMEndEvent(
                run_id=run_id,
                parent_run_id=parent_run_id,
                tags=tags,
                kwargs=kwargs,
                response=response.model_dump()
            )
        ))

    async def on_llm_error(
        self,
        error: BaseException,
        *,
        run_id: UUID,
        parent_run_id: Optional[UUID] = None,
        tags: Optional[List[str]] = None,
        **kwargs: Any,
    ) -> None:
        await self.handle_event(CallbackEvent(
            timestamp=time.time(),
            event=LLMErrorEvent(
                run_id=run_id,
                parent_run_id=parent_run_id,
                tags=tags,
                kwargs=kwargs,
                error=str(error)
            )
        ))

    async def on_tool_start(
        self,
        serialized: Dict[str, Any],
        input_str: str,
        *,
        run_id: UUID,
        parent_run_id: Optional[UUID] = None,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        inputs: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> None:
        await self.handle_event(CallbackEvent(
            timestamp=time.time(),
            event=ToolStartEvent(
                run_id=run_id,
                parent_run_id=parent_run_id,
                tags=tags,
                kwargs=kwargs,
                inputs={"input_str": input_str, **(inputs or {})},
                serialized=serialized,
                metadata=metadata
            )
        ))

    async def on_tool_end(
        self,
        output: Any,
        *,
        run_id: UUID,
        parent_run_id: Optional[UUID] = None,
        tags: Optional[List[str]] = None,
        **kwargs: Any,
    ) -> None:
        await self.handle_event(CallbackEvent(
            timestamp=time.time(),
            event=ToolEndEvent(
                run_id=run_id,
                parent_run_id=parent_run_id,
                tags=tags,
                kwargs=kwargs,
                output=str(output)
            )
        ))

    async def on_tool_error(
        self,
        error: BaseException,
        *,
        run_id: UUID,
        parent_run_id: Optional[UUID] = None,
        tags: Optional[List[str]] = None,
        **kwargs: Any,
    ) -> None:
        await self.handle_event(CallbackEvent(
            timestamp=time.time(),
            event=ToolErrorEvent(
                run_id=run_id,
                parent_run_id=parent_run_id,
                tags=tags,
                kwargs=kwargs,
                error=str(error)
            )
        ))


class TraceRecorder(BaseEventHandler):
    def __init__(self):
        super().__init__()
        self.traces: Dict[str, Trace] = {}
        self._root_run_ids: List[str] = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        for trace in self.traces.values():
            trace.finalize()

    async def handle_event(self, event: CallbackEvent) -> None:
        """Record an event to the appropriate trace."""
        event_dict = event.model_dump()

        run_id = event.run_id
        parent_run_id = event.parent_run_id

        # If this is a root run (no parent), create a new trace
        if parent_run_id is None:
            if run_id not in self.traces:
                self.traces[run_id] = Trace()
                self._root_run_ids.append(run_id)
            self.traces[run_id].add_event(event_dict)
            return

        # For child runs, find the root trace by searching for the parent
        for root_id, trace in self.traces.items():
            # Check if parent_run_id exists in this trace's events (use raw events for efficiency)
            for existing_event_dict in trace._events:
                if existing_event_dict["event"]["run_id"] == parent_run_id:
                    trace.add_event(event_dict)
                    return

        # If we can't find the parent, treat as new root (shouldn't happen normally)
        if run_id not in self.traces:
            self.traces[run_id] = Trace()
            self._root_run_ids.append(run_id)
        self.traces[run_id].add_event(event_dict)

    def get_trace(self, run_id: Optional[str] = None) -> Optional[Trace]:
        """Get a specific trace by run_id, or the first trace if run_id is None."""
        if run_id is not None:
            return self.traces.get(run_id)
        # Return the first trace if no run_id specified
        if self._root_run_ids:
            return self.traces.get(self._root_run_ids[0])
        return None

    def get_all_traces(self) -> Dict[str, Trace]:
        """Get all recorded traces indexed by their root run_id."""
        return self.traces.copy()

    def save(self, filepath: Union[str, Path], run_id: Optional[str] = None):
        """Save a specific trace or all traces."""
        if run_id is not None:
            trace = self.traces.get(run_id)
            if trace:
                trace.save(filepath)
        else:
            # Save all traces to a single file
            filepath = Path(filepath)
            all_traces = {
                run_id: trace.to_dict()
                for run_id, trace in self.traces.items()
            }
            with open(filepath, "w") as f:
                json.dump(all_traces, f, indent=2)
