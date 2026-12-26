import os,json,time,uuid,hashlib,io,zipfile,wave,urllib.request as U,urllib.error as E
base=os.environ.get("REST_TEST_URL","http://127.0.0.1:8080").rstrip("/")
def req(path,body=None):
    try:
        with U.urlopen(U.Request(base+path,data=None if body is None else json.dumps(body).encode(),headers={"Content-Type":"application/json"}),timeout=30) as h:return h.status,h.read()
    except E.HTTPError as h:return h.code,h.read()
def expect(path,code,body=None,error=None):
    c,b=req(path,body); assert c==code,(c,b); j=json.loads(b)
    if error:assert j["error"]["code"]==error,j
    return j
def payload():return dict(request_id="regression-"+uuid.uuid4().hex,language="pl",audio_format="wav",archive_format="zip",items=[dict(item_id="one",engine="piper",voice_id="pl_PL-gosia-medium",text="Test regresji REST.")])
def complete(p):
    jid=expect("/v1/jobs",202,p)["job_id"]
    for i in range(180):
        j=expect("/v1/jobs/"+jid,200)
        if j["status"] in ("completed","failed","completed_with_failures"):break
        time.sleep(1)
    assert j["status"]=="completed" and j["successful_items"]==1,j
    c,b=req("/v1/results/"+jid+"/archive"); assert c==200 and len(b)==j["byte_size"] and hashlib.sha256(b).hexdigest()==j["sha256"]
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        assert z.testzip() is None
        m=json.loads(z.read("manifest.json")); assert m["job_id"]==jid and m["items_succeeded"]==1
        x=m["items"][0]; raw=z.read(x["file"]); assert x["real_tts"] is True and hashlib.sha256(raw).hexdigest()==x["sha256"] and len(raw)==x["bytes"]
        with wave.open(io.BytesIO(raw)) as a:assert a.getnframes()>0
    return jid,b
def main():
    expect("/health",200); expect("/v1/capabilities",200)
    expect("/v1/jobs/nonexistent-"+uuid.uuid4().hex,404,error="unknown_job")
    p=payload(); p["audio_format"]="mp3"; expect("/v1/jobs",422,p,"unsupported_format")
    p=payload(); p["items"]*=2; expect("/v1/jobs",422,p)
    p=payload(); jid,b=complete(p)
    for i in range(3):assert expect("/v1/jobs",202,p)["job_id"]==jid
    p["items"][0]["text"]="Different payload."; expect("/v1/jobs",409,p,"request_id_conflict")
    other,_=complete(payload()); assert other!=jid and req("/v1/results/"+jid+"/archive")== (200,b)
    print("RESULT: PASS")
if __name__=="__main__":main()
