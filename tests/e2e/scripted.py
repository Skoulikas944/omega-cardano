"""Omega plugin for run_e2e.py only: a scripted LLM provider and a silent channel.

The provider answers request number N with the Nth tool call of the script and
writes down what it was sent. The channel delivers one message from the user.
"""

import json
import os
from pathlib import Path

import channels
import providers

FOLDER = Path(os.environ["E2E_FOLDER"])


class ScriptedProvider(providers.LLMProvider):

    def start(self) -> None:
        self.script = json.loads((FOLDER / "script.json").read_text(encoding="utf-8"))
        self.step = 0

    def stop(self) -> None:
        pass

    def chat(self, request):
        with open(FOLDER / "requests.jsonl", "a", encoding="utf-8") as handle:
            handle.write(json.dumps({
                "tools": [tool.name for tool in request.tools],
                "messages": [str(vars(message)) for message in request.messages],
                "results": {message.callid: message.content for message in request.messages
                            if getattr(message, "callid", None)},
            }) + "\n")
        step, self.step = self.step, self.step + 1
        if step >= len(self.script):
            (FOLDER / "done").touch()
            name, arguments = "nop", {}
        else:
            name, arguments = self.script[step]
        return providers.LLMResponse().add_tool_call(
            providers.LLMToolCall().with_id(f"call-{step}").with_name(name).with_arguments(arguments))


class SilentChannel(channels.CommChannel):

    def __init__(self):
        super().__init__()
        self.waiting = ["What is on the chain?"]

    def start(self) -> None:
        pass

    def stop(self) -> None:
        pass

    def receive(self) -> str:
        return self.waiting.pop() if self.waiting else ""

    def send(self, message: str) -> None:
        pass


def loadOmegaPlugin():
    providers.registerLLMProvider("Scripted", ScriptedProvider())
    channels.registerCommChannel("silent", SilentChannel())
