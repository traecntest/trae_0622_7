from typing import Optional, List, Dict
from PySide6.QtCore import QObject, Signal, QThread, Slot

from ..llm import QwenClient, GenerationResult
from ..models import Persona, Scene, Conversation


class GenerationWorker(QThread):
    finished = Signal(GenerationResult)
    progress = Signal(str)

    def __init__(
        self,
        client: QwenClient,
        user_input: str,
        persona: Optional[Persona] = None,
        scene: Optional[Scene] = None,
        target_audience: str = "",
        use_streaming: bool = True,
        parent=None,
    ):
        super().__init__(parent)
        self.client = client
        self.user_input = user_input
        self.persona = persona
        self.scene = scene
        self.target_audience = target_audience
        self.use_streaming = use_streaming
        self._is_running = True

    def run(self):
        system_prompt = self.persona.system_prompt if self.persona else ""
        context_prompt = self.scene.context_prompt if self.scene else ""

        if self.use_streaming:
            full_text = ""
            for chunk in self.client.generate_stream(
                self.user_input,
                system_prompt=system_prompt,
                context_prompt=context_prompt,
                target_audience=self.target_audience,
            ):
                if not self._is_running:
                    break
                if chunk.startswith("\n[错误"):
                    full_text = chunk.strip()
                    break
                full_text += chunk
                self.progress.emit(chunk)

            if not self._is_running:
                result = GenerationResult(
                    text=full_text,
                    success=True,
                )
            else:
                is_error = full_text.startswith("[错误")
                result = GenerationResult(
                    text=full_text,
                    success=not is_error,
                    error=full_text if is_error else None,
                )
            self.finished.emit(result)
        else:
            result = self.client.generate(
                self.user_input,
                system_prompt=system_prompt,
                context_prompt=context_prompt,
                target_audience=self.target_audience,
            )
            if result.success:
                self.progress.emit(result.text)
            self.finished.emit(result)

    def stop(self):
        self._is_running = False
        try:
            self.client.abort()
        except Exception:
            pass


class GenerationService(QObject):
    generation_started = Signal()
    generation_progress = Signal(str)
    generation_finished = Signal(GenerationResult)
    generation_error = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.client = QwenClient()
        self._worker: Optional[GenerationWorker] = None
        self._current_persona: Optional[Persona] = None
        self._current_scene: Optional[Scene] = None
        self._target_audience: str = ""

    def is_api_configured(self) -> bool:
        return self.client.is_configured()

    def set_persona(self, persona: Optional[Persona]):
        self._current_persona = persona

    def set_scene(self, scene: Optional[Scene]):
        self._current_scene = scene

    def set_target_audience(self, audience: str):
        self._target_audience = audience

    def get_current_persona(self) -> Optional[Persona]:
        return self._current_persona

    def get_current_scene(self) -> Optional[Scene]:
        return self._current_scene

    def generate(
        self,
        user_input: str,
        use_streaming: bool = True,
        save_to_history: bool = True,
    ):
        if not user_input.strip():
            self.generation_error.emit("请输入要润色的文本")
            return

        if self._worker and self._worker.isRunning():
            self._worker.stop()

        self.generation_started.emit()

        self._worker = GenerationWorker(
            client=self.client,
            user_input=user_input,
            persona=self._current_persona,
            scene=self._current_scene,
            target_audience=self._target_audience,
            use_streaming=use_streaming,
        )

        self._worker.progress.connect(self._on_progress)
        self._worker.finished.connect(self._on_finished)
        self._worker.start()

    @Slot(str)
    def _on_progress(self, chunk: str):
        self.generation_progress.emit(chunk)

    @Slot(GenerationResult)
    def _on_finished(self, result: GenerationResult):
        if result.success:
            self.generation_finished.emit(result)
        else:
            self.generation_error.emit(result.error or "生成失败")

    def save_to_history(
        self,
        original_text: str,
        polished_text: str,
    ):
        conversation = Conversation(
            original_text=original_text,
            polished_text=polished_text,
            persona_id=self._current_persona.id if self._current_persona else None,
            scene_id=self._current_scene.id if self._current_scene else None,
            target_audience=self._target_audience,
        )
        conversation.save()

    def cancel(self):
        if self._worker and self._worker.isRunning():
            self._worker.stop()

    def get_history(self, limit: int = 50) -> List[Conversation]:
        return Conversation.get_recent(limit)
