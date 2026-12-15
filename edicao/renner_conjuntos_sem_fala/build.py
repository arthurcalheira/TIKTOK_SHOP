import json,subprocess,sys
T=sys.argv[1]; R=sys.argv[2]; sh=json.load(open(f"{T}/shots.json")); lst=[]; t=0; starts=[]
for k,(f,a,b) in enumerate(sh):
    d=round(b-a,3); o=f"{T}/seg/{k:03d}.mov"; starts.append(round(t,3)); t+=d
    subprocess.run(["ffmpeg","-v","error","-y","-ss",str(a),"-i",f"{R}/{f}.MOV","-f","lavfi","-i","anullsrc=r=48000:cl=mono","-t",str(d),
      "-map","0:v","-map","1:a","-vf","fps=30,scale=1080:1920,setsar=1","-c:v","libx264","-crf","16","-preset","fast","-pix_fmt","yuv420p","-c:a","pcm_s16le",o],check=True)
    lst.append(f"file '{o}'")
open(f"{T}/seg/list.txt","w").write("\n".join(lst))
subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",f"{T}/seg/list.txt","-c","copy",f"{T}/cut.mov"],check=True)
json.dump({"starts":starts,"tot":round(t,3),"src":[s[0] for s in sh]},open(f"{T}/starts.json","w"))
print(starts,round(t,3))
