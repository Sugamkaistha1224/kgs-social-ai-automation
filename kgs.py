"""KGS Social AI: deterministic source-backed content, local media and guarded Instagram publishing."""
import argparse, datetime as dt, hashlib, json, os, pathlib, subprocess, sys, time, re, secrets
from zoneinfo import ZoneInfo
from urllib.parse import urlsplit, unquote
from PIL import Image, ImageDraw, ImageFont, features
import requests

ROOT=pathlib.Path(__file__).resolve().parent
STATE=ROOT/"data/status.json"
SLOTS={"morning":"08:00","afternoon":"13:00","evening":"20:00"}
WEBSITE="https://www.kaisthagroups.com"
PORTFOLIO="https://sugamkaistha.vercel.app/"
FONT="/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"
REG="/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf"
LOGO=ROOT/"assets/logo.png"

def ledger():
    return json.loads(STATE.read_text())

def save_record(record):
    data=ledger()
    data["records"]=[r for r in data["records"] if r["id"]!=record["id"]]+[record]
    STATE.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")

def persist(record):
    save_record(record)
    if os.getenv("GITHUB_ACTIONS")=="true":
        subprocess.run(["git","add","data/status.json"],check=True)
        if subprocess.run(["git","diff","--cached","--quiet"]).returncode == 0: return
        subprocess.run(["git","commit","-m",f"KGS log {record['id']} {record['status']}"],check=True)
        subprocess.run(["git","push","origin","HEAD"],check=True)

def checked(response):
    if not response.ok:
        # Never log token, URLs, provider errors or request secrets.
        raise RuntimeError(f"Provider HTTP {response.status_code}")
    body=response.json()
    if "error" in body: raise RuntimeError("Provider returned an error")
    return body

def get_topic(date,slot):
    topics=json.loads((ROOT/"data/topics.json").read_text())
    index=(date.toordinal()*3+list(SLOTS).index(slot))%len(topics)
    topic=dict(topics[index])
    # Keep face / personal attribution absent from public content. Portfolio is linked by request.
    if "github.com" in topic["link"]: topic["link"]=WEBSITE
    return topic

def caption(topic,slot):
    base=topic["title"]+" ✨\n"+"\n".join("• "+s for s in topic["facts"])
    tags="#KaisthaGroups #HindiTech #AI #TechEducation #"+topic["tag"]
    # Links are not guaranteed clickable in Instagram captions.
    return base+"\n\nऔर जानें: "+topic["link"]+"\n"+WEBSITE+"\n"+PORTFOLIO+"\n\n"+tags

def optional_caption(topic,slot):
    # Only send the public educational facts; no credentials, personal details or unpublished research.
    key=os.getenv("GEMINI_API_KEY")
    model=os.getenv("GEMINI_MODEL")
    if not key or not model or os.getenv("GEMINI_FREE_CONFIRMED")!="true": return caption(topic,slot)
    try:
        prompt="Rewrite ONLY this educational Hindi hook in max 60 characters. No personal names, claims, links, prices, hashtags or promises. Return plain Hindi. Title: "+topic["title"]
        if not re.fullmatch(r"[A-Za-z0-9._-]+",model): raise ValueError()
        r=requests.post("https://generativelanguage.googleapis.com/v1beta/models/"+model+":generateContent",headers={"x-goog-api-key":key},json={"contents":[{"parts":[{"text":prompt}]}],"generationConfig":{"maxOutputTokens":80,"temperature":0.4}},timeout=25)
        hook=checked(r)["candidates"][0]["content"]["parts"][0]["text"].strip()
        # Guard against unexpected AI output; facts are never generated.
        if not (5<=len(hook)<=60 and re.fullmatch(r"[\u0900-\u097f\s!?।]+",hook)): return caption(topic,slot)
        return hook+"\n"+caption(topic,slot)
    except Exception:
        return caption(topic,slot)

def font(size,bold=True): return ImageFont.truetype(FONT if bold else REG,size,layout_engine=ImageFont.Layout.RAQM)
def latin(size,bold=True):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-"+("Bold" if bold else "Book")+".ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",size)
def visual_hindi(text):
    words={"AI":"एआई","3D":"थ्री-डी","AR":"एआर","OTP":"ओटीपी","API":"एपीआई","MindMap Studios":"माइंडमैप स्टूडियो","AI Garden":"एआई गार्डन"}
    for original,replacement in sorted(words.items(), key=lambda x:-len(x[0])):
        text=text.replace(original,replacement)
    return text.replace("•","।")
def wrap(draw,text,f,maxw):
    lines=[]; line=""
    for word in text.split():
        check=(line+" "+word).strip()
        if line and draw.textlength(check,font=f)>maxw: lines.append(line); line=word
        else: line=check
    return lines+[line] if line else lines

def card(path,title,subtitle,number,size=(1080,1920),tag="TECH"):
    if not LOGO.is_file() or not features.check_feature("raqm"): raise RuntimeError("Logo or Hindi shaping unavailable")
    title=visual_hindi(title); subtitle=visual_hindi(subtitle)
    w,h=size
    im=Image.new("RGB",size,"#0b1328"); d=ImageDraw.Draw(im)
    for y in range(h):
        t=y/h; d.line((0,y,w,y),fill=(int(9+13*t),int(16+30*t),int(37+45*t)))
    for i in range(-h,w,90): d.line((i,0,i+h,h),fill="#172943",width=1)
    d.rounded_rectangle((60,65,w-60,h-65),radius=48,outline="#3b536a",width=3)
    logo=Image.open(LOGO).convert("RGBA"); logo.thumbnail((112,112))
    im.paste(logo,(100,104),logo)
    d.text((230,119),"KAISTHAGROUPS",font=latin(37),fill="#f2f8ff")
    d.text((230,168),"AI  /  TECHNOLOGY  /  RESEARCH",font=latin(22,False),fill="#82d7dd")
    # Central content, safe margins, readable typography
    d.rounded_rectangle((100,int(h*.28),w-100,int(h*.76)),radius=35,fill="#101f35",outline="#278b9d",width=3)
    d.text((140,int(h*.32)),tag.upper()[:25],font=latin(30),fill="#64e1dd")
    tf=font(82 if len(title)<25 else 72); y=int(h*.38)
    for line in wrap(d,title,tf,w-280):
        d.text((140,y),line,font=tf,fill="#f8fafc"); y+=100
    sf=font(48,False); y+=28
    for line in wrap(d,subtitle,sf,w-280):
        d.text((140,y),line,font=sf,fill="#c4d5e7"); y+=65
    d.text((100,int(h*.84)),"BUILDING THE FUTURE TOGETHER",font=latin(32),fill="#64e1dd")
    d.text((100,int(h*.88)),"kaisthagroups.com",font=latin(29,False),fill="#e2ebf4")
    d.text((w-185,int(h*.88)),number,font=latin(31),fill="#64e1dd")
    im.save(path,quality=92)

def render(date,slot,out,visual_test=False):
    out.mkdir(parents=True,exist_ok=True)
    topic=get_topic(date,slot)
    text=optional_caption(topic,slot)
    (out/"caption.txt").write_text(text)
    typ="IMAGE" if slot=="afternoon" else "REELS"
    if typ=="IMAGE":
        card(out/"post.jpg",topic["title"],"  ".join(topic["facts"][:2]),"01",(1080,1350),topic["tag"])
        return out/"post.jpg",None,text
    cover=out/"cover.jpg"
    card(cover,topic["title"],"तीन बातें जो जानना ज़रूरी है","01",tag=topic["tag"])
    frames=[cover]
    for i,f in enumerate(topic["facts"],1):
        p=out/f"slide{i}.jpg"; card(p,topic["title"],f,f"0{i+1}",tag=topic["tag"]); frames.append(p)
    audio=out/"voice.wav"
    script=visual_hindi("। ".join([topic["title"]]+topic["facts"]+["ऐसी तकनीकी जानकारी के लिए कैस्था ग्रुप्स को फॉलो करें।"]))
    if visual_test:
        subprocess.run(["ffmpeg","-loglevel","error","-y","-f","lavfi","-i","anullsrc=r=24000:cl=mono","-t","24",str(audio)],check=True)
    else:
        subprocess.run(["espeak-ng","-v","hi","-s","145","-w",str(audio),script],check=True)
    duration=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",str(audio)]).decode().strip())
    duration=max(20.0,duration+0.5)
    if duration>45: raise RuntimeError("Narration exceeds 45 seconds; revise topic")
    # Four short visual beats.
    concat=out/"frames.txt"; concat.write_text("".join(f"file '{p.resolve()}'\nduration {duration/len(frames):.3f}\n" for p in frames)+f"file '{frames[-1].resolve()}'\n")
    video=out/"reel.mp4"
    subprocess.run(["ffmpeg","-loglevel","error","-y","-f","concat","-safe","0","-i",str(concat),"-i",str(audio),"-map","0:v","-map","1:a","-t",str(duration),"-af","apad","-vf","fps=30,format=yuv420p","-c:v","libx264","-preset","fast","-crf","23","-c:a","aac","-b:a","96k","-movflags","+faststart",str(video)],check=True)
    return video,cover,text

def required(name):
    v=os.getenv(name)
    if not v: raise RuntimeError("Missing configuration: "+name)
    return v

def cloud_credentials():
    combined=os.getenv("CLOUDINARY_URL","").strip()
    if combined:
        # The GitHub secret should contain the URL only, not CLOUDINARY_URL=.
        if combined.startswith("CLOUDINARY_URL="):
            combined=combined.split("=",1)[1]
        try:
            parsed=urlsplit(combined)
            cloud=parsed.hostname or ""
            key=unquote(parsed.username or "")
            secret=unquote(parsed.password or "")
            if parsed.scheme!="cloudinary" or parsed.port is not None or parsed.path not in ("","/") or parsed.query or parsed.fragment:
                raise ValueError()
        except ValueError:
            raise RuntimeError("Invalid Cloudinary environment variable format") from None
    else:
        cloud=required("CLOUDINARY_CLOUD_NAME")
        key=required("CLOUDINARY_API_KEY")
        secret=required("CLOUDINARY_API_SECRET")
    if not re.fullmatch(r"[A-Za-z0-9_-]+",cloud) or not re.fullmatch(r"[0-9]+",key) or not re.fullmatch(r"[A-Za-z0-9_-]+",secret):
        raise RuntimeError("Invalid Cloudinary credential format")
    return cloud,(key,secret)

def cloud_check():
    cloud,auth=cloud_credentials()
    usage=checked(requests.get(f"https://api.cloudinary.com/v1_1/{cloud}/usage",auth=auth,timeout=20))
    credits=usage.get("credits",{})
    # If provider does not expose a verifiable limit, fail closed.
    if not isinstance(credits,dict) or float(credits.get("limit",0))<=0 or float(credits["limit"])>25 or float(credits.get("usage",999))>=float(credits["limit"])*.75:
        raise RuntimeError("Cannot verify sufficient Cloudinary free quota")
    return cloud,auth

def upload(path,cloud,auth,kind):
    ts=str(int(time.time())); public_id="kgs-social/"+secrets.token_hex(12)
    params={"public_id":public_id,"timestamp":ts}
    sig=hashlib.sha1(("&".join(f"{k}={params[k]}" for k in sorted(params))+auth[1]).encode()).hexdigest()
    with path.open("rb") as f:
        obj=checked(requests.post(f"https://api.cloudinary.com/v1_1/{cloud}/{kind}/upload",data={**params,"api_key":auth[0],"signature":sig},files={"file":f},timeout=180))
    return obj["secure_url"],obj["public_id"],kind

def cleanup(asset,cloud,auth):
    _,pid,kind=asset; ts=str(int(time.time())); sig=hashlib.sha1(f"public_id={pid}&timestamp={ts}{auth[1]}".encode()).hexdigest()
    checked(requests.post(f"https://api.cloudinary.com/v1_1/{cloud}/{kind}/destroy",data={"public_id":pid,"timestamp":ts,"api_key":auth[0],"signature":sig},timeout=30))

def instagram_connection():
    token=required("INSTAGRAM_ACCESS_TOKEN")
    account=os.getenv("INSTAGRAM_ACCOUNT_ID","").strip()
    version=os.getenv("META_API_VERSION") or "v27.0"
    host=os.getenv("META_GRAPH_HOST") or "graph.facebook.com"
    expected=(os.getenv("INSTAGRAM_EXPECTED_USERNAME") or "kaisthagroups").lower()
    if not re.fullmatch(r"v\d+\.\d+",version) or (account and not account.isdigit()):
        raise RuntimeError("Invalid Instagram configuration")
    if host not in ("graph.instagram.com","graph.facebook.com"):
        raise RuntimeError("Invalid Meta API host")
    base=f"https://{host}/{version}"; headers={"Authorization":"Bearer "+token}
    if not account:
        if host=="graph.facebook.com":
            assigned=checked(requests.get(f"{base}/me/assigned_instagram_accounts",headers=headers,params={"fields":"id,username","limit":100},timeout=30))
            matches=[str(item.get("id","")) for item in assigned.get("data",[]) if item.get("username","").lower()==expected]
            if len(matches)!=1 or not matches[0].isdigit():
                raise RuntimeError("Expected Instagram account not found; verify authorization")
            account=matches[0]
        else:
            me=checked(requests.get(f"{base}/me",headers=headers,params={"fields":"user_id,username"},timeout=30))
            account=str(me.get("user_id") or me.get("id") or "")
            if not account.isdigit() or me.get("username","").lower()!=expected:
                raise RuntimeError("Instagram identity mismatch")
    me=checked(requests.get(f"{base}/{account}",headers=headers,params={"fields":"id,username"},timeout=30))
    if str(me.get("id"))!=account or me.get("username","").lower()!=expected:
        raise RuntimeError("Instagram identity mismatch")
    return base,headers,account

def check_connection():
    try:
        instagram_connection()
    except Exception:
        print("Instagram connection failed. Check token, permissions and account assignment.",file=sys.stderr)
        raise SystemExit(1) from None
    print("Verified Instagram account identity. No content published.")
    try:
        cloud_check()
    except RuntimeError as exc:
        # Only fixed, non-secret diagnostics are allowed in public CI logs.
        msg=str(exc)
        if msg in ("Invalid Cloudinary environment variable format","Invalid Cloudinary credential format","Cannot verify sufficient Cloudinary free quota","Provider returned an error") or re.fullmatch(r"Provider HTTP [0-9]{3}",msg) or msg in ("Missing configuration: CLOUDINARY_CLOUD_NAME","Missing configuration: CLOUDINARY_API_KEY","Missing configuration: CLOUDINARY_API_SECRET"):
            print("Cloudinary check: "+msg,file=sys.stderr)
        else:
            print("Cloudinary check: unclassified error",file=sys.stderr)
        raise SystemExit(1) from None
    except Exception:
        print("Cloudinary check: request or quota response could not be validated",file=sys.stderr)
        raise SystemExit(1) from None
    print("Cloudinary credentials and free quota verified. No media uploaded.")

def publish(media,cover,text,record):
    base,headers,account=instagram_connection()
    cloud,auth=cloud_check()
    assets=[]
    try:
        reel=media.suffix==".mp4"; a=upload(media,cloud,auth,"video" if reel else "image"); assets.append(a)
        payload={"caption":text}
        if reel:
            payload.update(media_type="REELS",video_url=a[0],share_to_feed="true")
            b=upload(cover,cloud,auth,"image"); assets.append(b); payload["cover_url"]=b[0]
        else: payload["image_url"]=a[0]
        container=checked(requests.post(f"{base}/{account}/media",headers=headers,data=payload,timeout=45))["id"]
        for _ in range(45):
            status=checked(requests.get(f"{base}/{container}",headers=headers,params={"fields":"status_code"},timeout=20)).get("status_code")
            if status=="FINISHED": break
            if status in ("ERROR","EXPIRED"): raise RuntimeError("Instagram media processing failed")
            time.sleep(6)
        else: raise RuntimeError("Instagram media processing timed out")
        # Durable marker BEFORE final call. An ambiguous response must not be retried automatically.
        record["status"]="publish_pending"; record["container_id"]=container; persist(record)
        result=checked(requests.post(f"{base}/{account}/media_publish",headers=headers,data={"creation_id":container},timeout=45))
        record.update(status="published",instagram_media_id=result["id"],published_at=dt.datetime.now(dt.timezone.utc).isoformat())
        persist(record)
        for item in assets:
            try: cleanup(item,cloud,auth)
            except Exception: print("Temporary asset cleanup needs review")
    except Exception:
        # Do not remove media if publication may have succeeded; reconcile in Instagram first.
        if record.get("status")!="publish_pending":
            for item in assets:
                try: cleanup(item,cloud,auth)
                except Exception: pass
        raise

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--slot",choices=SLOTS); p.add_argument("--check-connection",action="store_true"); p.add_argument("--date"); p.add_argument("--publish",action="store_true"); p.add_argument("--visual-test",action="store_true")
    args=p.parse_args()
    if args.check_connection:
        if args.publish or args.visual_test: p.error("Connection check cannot publish or render")
        check_connection(); return
    if not args.slot: p.error("--slot is required for media generation")
    date=dt.date.fromisoformat(args.date) if args.date else dt.datetime.now(ZoneInfo("Asia/Kolkata")).date()
    identifier=f"{date}-{args.slot}"; old=next((r for r in ledger()["records"] if r["id"]==identifier),None)
    if old and old["status"] in ("published","publish_pending"):
        print("Already published or publication uncertain; skipped."); return
    if args.publish and (args.visual_test or os.getenv("PUBLISH_ENABLED")!="true" or os.getenv("FREE_TIER_CONFIRMED")!="true"): raise RuntimeError("Safe publishing gate closed")
    out=ROOT/"out"/identifier
    record={"id":identifier,"date":str(date),"slot":args.slot,"status":"generating","title":get_topic(date,args.slot)["title"],"time":SLOTS[args.slot]}
    try:
        media,cover,text=render(date,args.slot,out,args.visual_test)
        record["status"]="preview"; record["caption"]=text
        (out/"report.json").write_text(json.dumps(record,ensure_ascii=False,indent=2))
        if args.publish: publish(media,cover,text,record)
        elif not args.visual_test: persist(record)
        print("Created "+str(media.relative_to(ROOT))+"; status "+record["status"])
    except Exception as e:
        if args.publish and record.get("status") not in ("publish_pending","published"): record["status"]="failed"
        if not args.visual_test: persist(record)
        print("Run failed safely: "+type(e).__name__,file=sys.stderr); raise SystemExit(1)
if __name__=="__main__": main()
