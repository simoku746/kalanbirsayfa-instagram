"""posted/ içindeki dikey videodan 1920x1080 yatay sürüm üretir (yan paneller + kapanış kartı)."""
import subprocess, sys
def build(src, side, outro, cut, out):
    fo = max(cut - 0.5, 0)
    fc = (f"[0:v]trim=0:{cut},setpts=PTS-STARTPTS,split[a][b];"
          "[a]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,boxblur=40:2,eq=brightness=-0.22:saturation=0.7[bg];"
          "[b]scale=-2:1080[fg];[bg][fg]overlay=(W-w)/2:0[v1];"
          f"[v1][1:v]overlay=0:0,fade=in:0:12,fade=out:st={fo}:d=0.5,fps=30,format=yuv420p,setsar=1[v];"
          f"[0:a]atrim=0:{cut},asetpts=PTS-STARTPTS,afade=t=out:st={max(cut-0.8,0)}:d=0.8,aresample=48000,aformat=channel_layouts=stereo[a0];"
          "[2:v]fade=in:0:15,fade=out:st=3.4:d=0.6,fps=30,format=yuv420p,setsar=1[o];"
          "[v][a0][o][3:a]concat=n=2:v=1:a=1[vo][ao]")
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-i', side, '-loop', '1', '-t', '4', '-i', outro,
                    '-f', 'lavfi', '-t', '4', '-i', 'anullsrc=r=48000:cl=stereo', '-filter_complex', fc,
                    '-map', '[vo]', '-map', '[ao]', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21',
                    '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], check=True)
if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), sys.argv[5])
