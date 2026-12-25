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

hw=dict(w.LANGUAGE_HOTWORDS)
for i,t in enumerate(["이 pull request 머지하고 deploy 해 주세요.","README도 업데이트해 주세요.","React 컴포넌트에서 API 호출이 실패해요.","GitHub에 커밋하고 push 해 주세요.","validation 에러가 나요.","오늘 meeting은 cancel 됐어요."]):
    for k,h in (("hotword",hw),("none",{})):
        w.LANGUAGE_HOTWORDS=h; print("###",k,t,"->",go(i,t,"Yuna","ko"),flush=True)
