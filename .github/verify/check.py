import sys, subprocess, re, json, io, contextlib, numpy as np
sys.path.insert(0, "mlx-worker")
import mlx_worker as w
w.handle_load("handy-computer/Fun-ASR-MLT-Nano-2512-gguf/Fun-ASR-MLT-Nano-2512-Q8_0.gguf"); w.handle_warmup()
S=" [[slnc 400]] "
def go(i,text,voice,lang):
    p=f"/tmp/{i}.wav"; subprocess.run(["say","-v",voice,"-o",p,"--data-format=LEI16@16000",text],check=True)
    return w._transcribe_gguf(p,lang)
ko=["회의는 세 시에 시작합니다."+S+"네."+S+"자료는 제가 준비할게요.","음"+S+"그러니까"+S+"내일 아침 아홉 시까지 보내 주시면 됩니다.","물 좀 주세요."+S+"커피도요."+S+"고마워요.","주말에 뭐 했어요?"+S+"영화 봤어요."+S+"재밌었어요.",
"이 pull request 머지하고 deploy 해 주세요."+S+"README도 업데이트해 주세요.","서버를 재시작해 주세요."+S+"로그도 보내 주세요.","네.","잠깐만요.","오류가 있어요."]
fail=0
for i,t in enumerate(ko):
    o=go(i,t,"Yuna","ko"); b=bool(re.search("[\u3040-\u30ff\u4e00-\u9fff]",o)) or not re.search("[가-힣]",o); fail+=b
    print("###","BAD" if b else "ok ",t.replace(S," / "),"->",o,flush=True)
print("### en",go("e","Please fix this bug."+S+"Yes."+S+"And commit it when you are done.","Samantha","en"))
print("### auto en",go("e2","Please fix this bug."+S+"Then add a test.","Samantha","auto"))
import soundfile as sf
def t(n,f):
    try: print("###",n,repr(f()),flush=True)
    except Exception as e: print("###",n,"ERR",type(e).__name__,str(e)[:200],flush=True)
r=np.random.default_rng(0); hw=dict(w.LANGUAGE_HOTWORDS)
for n,x in {"silence2s":np.zeros(32000),"noise.01":r.normal(0,.01,32000),"noise.003":r.normal(0,.003,48000),"click":np.where(np.arange(32000)%16000<200,.3,0.)}.items():
    sf.write("/tmp/z.wav",x.astype(np.float32),16000)
    print("###",n,"spans",w._speech_spans(x.astype(np.float32)))
    for k,h in (("hotword",hw),("none",{})):
        w.LANGUAGE_HOTWORDS=h; t(f"{n} {k}",lambda: w._transcribe_gguf("/tmp/z.wav","ko"))
sys.exit(fail>0)
