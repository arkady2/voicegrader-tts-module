
import ast
import inspect
import hashlib
from pathlib import Path

import app

source = Path(app.__file__).read_text()
assert hashlib.sha256(source.encode()).hexdigest()=="060107725811bf68b6758bd8bca2133dc3a241abb4e22dad43062800965f029f"

print("PASS: qualified application source")

assert app.OMNIVOICE_REF_TEXT.strip()
default = Path(app.OMNIVOICE_SPEAKER_WAV)
assert default.is_file()

from types import SimpleNamespace

def resolve(metadata):
    return app.resolve_generation_settings(
        SimpleNamespace(metadata=metadata,language="pl")
    )

settings = resolve({})
assert settings["ref_text"]==app.OMNIVOICE_REF_TEXT
print("PASS: default reference transcript")

custom = Path("/tmp/custom-reference.wav")
custom.write_bytes(default.read_bytes())

settings = resolve({"ref_audio":str(custom)})
assert not settings["ref_text"]
print("PASS: no default transcript assigned to custom reference")

settings = resolve({
    "ref_audio":str(custom),
    "ref_text":"Explicit reference transcript."
})
assert settings["ref_text"]=="Explicit reference transcript."
print("PASS: explicit custom transcript preserved")

tree = ast.parse(source)
candidates = []

for node in tree.body:
    if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):
        body = ast.get_source_segment(source,node) or ""
        if "ref_text" in body and ".generate(" in body:
            candidates.append(node)

assert len(candidates)==1, [x.name for x in candidates]
node = candidates[0]
fn = getattr(app,node.name)

print("SYNTHESIS FUNCTION:",node.name)
print("SIGNATURE:",inspect.signature(fn))

calls = []

class ModelTrap:
    _asr_pipe = None

    def generate(self,*args,**kwargs):
        calls.append("generate")
        raise AssertionError("Invalid reference reached model generation")

    def load_asr_model(self,*args,**kwargs):
        calls.append("load_asr_model")
        raise AssertionError("ASR initialization attempted")

    def transcribe(self,*args,**kwargs):
        calls.append("transcribe")
        raise AssertionError("ASR transcription attempted")

app.load_model = lambda: ModelTrap()
app.torch.cuda.synchronize = lambda *a,**k: None
app.torch.cuda.reset_peak_memory_stats = lambda *a,**k: None

values = {
    "wav_path":Path("/tmp/reference-validation-output.wav"),
    "text":"Reference validation test.",
    "language":"pl",
    "language_id":"pl",
    "ref_audio":str(custom),
    "ref_text":None,
    "num_step":16,
    "speed":1.0,
    "instruct":None
}

signature = inspect.signature(fn)
kwargs = {}

for name,param in signature.parameters.items():
    if name in values:
        kwargs[name]=values[name]
    elif param.default is inspect.Parameter.empty:
        raise RuntimeError("Unsupported required parameter: "+name)

assert "ref_audio" in kwargs
assert "ref_text" in kwargs

for missing in [None,"","   "]:
    kwargs["ref_text"]=missing
    try:
        fn(**kwargs)
    except ValueError as exc:
        message=str(exc).lower()
        assert any(x in message for x in ["ref_text","transcript","transkrypc","asr"]),str(exc)
        assert not calls,calls
        print("PASS: missing or blank custom transcript rejected:",repr(missing))
    else:
        raise AssertionError("Invalid reference was accepted")

print("PASS: no model generation or ASR calls")
print("REGRESSION PASS")
