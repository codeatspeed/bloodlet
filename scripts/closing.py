#!/usr/bin/env python3
"""Does a closed session leave Bloodlet's list, with the real agents?

  scripts/closing.py BLOODLET opencode|opencode1|codex|agy [PROGRAM]

Opens two sessions in one folder, quits one and kills the other, and prints how long Bloodlet took to notice.
With `opencode` and `codex`, a window without a session stays open there all along. Run it once at a time for each
agent: Bloodlet sees every process on the machine, so two runs mistake each other's for their own.
Linux only; needs `pip install pyte`. Everything happens in a home of its own, against a made-up model on this
machine, so it needs no account and costs nothing. `opencode` is version 2 or later; `opencode1` uses version 1's
`opencode run`. Antigravity needs an account, so `agy` is a stand-in with its name and its format of transcript.
"""
import fcntl,json,os,pty,shutil,signal,struct,subprocess,sys,tempfile,termios,threading,time
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
import pyte

# The model: it first calls a shell tool, then says "done".
class H(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.0'
    def log_message(s,*a): pass
    def do_GET(s):
        s.send_response(200); s.send_header('content-type','application/json'); s.end_headers(); s.wfile.write(b'{"object":"list","data":[{"id":"m1","object":"model"}],"models":[]}')
    def ev(s,o,name=None):
        if name: s.wfile.write(f'event: {name}\n'.encode())
        s.wfile.write(b'data: '+(o if isinstance(o,bytes) else json.dumps(o).encode())+b'\n\n'); s.wfile.flush()
    def do_POST(s):
        b=json.loads(s.rfile.read(int(s.headers.get('content-length',0))) or b'{}')
        s.send_response(200); s.send_header('content-type','text/event-stream'); s.end_headers()
        if s.path.endswith('/chat/completions'):
            msgs=b.get('messages',[]); tools=[t['function']['name'] for t in b.get('tools') or []]
            sh=next((t for t in tools if t in('bash','shell')),None)
            slow='wait please' in json.dumps(msgs) and sum(m['role']=='tool' for m in msgs)==1; call=sh and (msgs[-1]['role']=='user' or slow)
            base={'id':'c1','object':'chat.completion.chunk','created':int(time.time()),'model':'m1'}
            if call:
                props=next(t for t in b['tools'] if t['function']['name']==sh)['function']['parameters']['properties']
                a={'command':'sleep 200' if slow else 'ls /nonexistent-dir; exit 3'}
                if 'description' in props: a['description']='List'
                s.ev({**base,'choices':[{'index':0,'delta':{'role':'assistant','tool_calls':[{'index':0,'id':f'call_{time.time_ns()}','type':'function','function':{'name':sh,'arguments':json.dumps(a)}}]},'finish_reason':None}]})
                s.ev({**base,'choices':[{'index':0,'delta':{},'finish_reason':'tool_calls'}],'usage':{'prompt_tokens':1000,'completion_tokens':50,'total_tokens':1050,'prompt_tokens_details':{'cached_tokens':600}}})
            else:
                s.ev({**base,'choices':[{'index':0,'delta':{'role':'assistant','content':'done'},'finish_reason':None}]})
                s.ev({**base,'choices':[{'index':0,'delta':{},'finish_reason':'stop'}],'usage':{'prompt_tokens':1200,'completion_tokens':7,'total_tokens':1207,'prompt_tokens_details':{'cached_tokens':1000}}})
            s.ev(b'[DONE]')
        else:
            r={'id':f'resp_{time.time_ns()}','object':'response','status':'completed','model':'m1','output':[{'type':'message','role':'assistant','id':'m','content':[{'type':'output_text','text':'done'}]}],'usage':{'input_tokens':1200,'input_tokens_details':{'cached_tokens':1000},'output_tokens':7,'output_tokens_details':{'reasoning_tokens':0},'total_tokens':1207}}
            s.ev({'type':'response.created','response':{'id':r['id']}},'response.created')
            s.ev({'type':'response.output_item.done','output_index':0,'item':r['output'][0]},'response.output_item.done')
            s.ev({'type':'response.completed','response':r},'response.completed')

# A terminal.
def write_home(home,port):
    os.makedirs(home+'/.config/opencode',exist_ok=True); os.makedirs(home+'/.codex',exist_ok=True)
    json.dump({'$schema':'https://opencode.ai/config.json','autoupdate':False,'model':'mock/m1','small_model':'mock/m1','provider':{'mock':{'npm':'@ai-sdk/openai-compatible','name':'Mock','options':{'baseURL':f'http://127.0.0.1:{port}/v1','apiKey':'x'},'models':{'m1':{'name':'m1','tool_call':True,'limit':{'context':100000,'output':4000}}}}}},open(home+'/.config/opencode/opencode.json','w'))
    open(home+'/.codex/config.toml','w').write(f'model="m1"\nmodel_provider="mock"\ncheck_for_update_on_startup=false\n[model_providers.mock]\nname="mock"\nbase_url="http://127.0.0.1:{port}/v1"\nwire_api="responses"\nsupports_websockets=false\n')
def env(home): return {'HOME':home,'PATH':os.environ['PATH'],'TERM':'xterm-256color','LANG':'C.UTF-8','SHELL':'/bin/bash'}
class Tui:
    def __init__(s,cmd,home,cwd):
        os.makedirs(cwd,exist_ok=True); s.screen=pyte.Screen(110,36); s.st=pyte.ByteStream(s.screen)
        s.pid,s.fd=pty.fork()
        if s.pid==0:
            os.chdir(cwd); os.execvpe(cmd[0],cmd,env(home))
        fcntl.ioctl(s.fd,termios.TIOCSWINSZ,struct.pack('HHHH',36,110,0,0)); threading.Thread(target=s.rd,daemon=True).start()
    def rd(s):
        try:
            while True:
                d=os.read(s.fd,65536)
                if b'\x1b[6n' in d: os.write(s.fd,b'\x1b[1;1R')
                if b'\x1b[c' in d: os.write(s.fd,b'\x1b[?62;22c')
                if b'\x1b]11;?' in d: os.write(s.fd,b'\x1b]10;rgb:ffff/ffff/ffff\x07\x1b]11;rgb:0000/0000/0000\x07')
                s.raw=getattr(s,'raw',b'')+d
                try: s.st.feed(d)
                except Exception: pass
        except OSError: pass
    def text(s): return '\n'.join(l.rstrip() for l in s.screen.display if l.strip())
    def send(s,t): os.write(s.fd,t.encode())
    def wait(s,f,t=25):
        e=time.time()+t
        while time.time()<e:
            if f(s.text()): return True
            time.sleep(.1)
        return False
    def alive(s):
        try: return os.waitpid(s.pid,os.WNOHANG)[0]==0
        except ChildProcessError: return False
    def kill(s,sig=signal.SIGKILL):
        # As when a terminal dies: everything in it is killed.
        out=subprocess.run(['ps','-eo','pid,sid'],capture_output=True,text=True).stdout.split('\n')[1:]
        for l in out:
            if l.split()[1:]==[str(s.pid)]:
                try: os.kill(int(l.split()[0]),sig)
                except OSError: pass

model=ThreadingHTTPServer(('127.0.0.1',0),H); threading.Thread(target=model.serve_forever,daemon=True).start()
B,which=os.path.abspath(sys.argv[1]),sys.argv[2]; program=sys.argv[3] if len(sys.argv)>3 else {'codex':'codex'}.get(which,'opencode')
home=tempfile.mkdtemp(prefix='bloodlet-closing-'); write_home(home,model.server_port)
cwd=home+'/work/shop'; os.makedirs(cwd)
if which=='codex': open(home+'/.codex/config.toml','a').write(f'[projects."{cwd}"]\ntrust_level="trusted"\n')
cmd=[program]
def ids(j): return {x['id']:x['status'] for x in j['sessions']}
j=None; seen=0
def look():
    return ids(json.loads(j.stdout.readline()))
def until(f,limit=12):
    t=time.time(); s=None
    while time.time()-t<limit:
        s=look()
        if f(s): return f'{time.time()-t:.1f} s',s
    return 'NEVER',s
def open_(s): return sorted(k for k,v in s.items() if v!='closed')
if which=='agy':
    # No account here, so the program is a stand-in with its name; the transcript is in its format.
    shutil.copy('/usr/bin/sleep',home+'/agy')
    def session(n):
        d=f'{home}/.gemini/antigravity-cli/brain/conv{n}/.system_generated/logs'; os.makedirs(d)
        p=subprocess.Popen([home+'/agy','600'],cwd=cwd); time.sleep(.3)
        open(d+'/transcript.jsonl','w').write(json.dumps({'step_index':1,'type':'PLANNER_RESPONSE','status':'DONE','created_at':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime(time.time()+1)),'model':'gemini-4-neon-high','input_tokens':100,'output_tokens':5})+'\n')
        open(home+'/.gemini/antigravity-cli/history.jsonl','a').write(json.dumps({'conversationId':f'conv{n}','workspace':cwd})+'\n'); return p
    a=session(1); time.sleep(2); b=session(2)
    quit_=lambda: (a.terminate(),a.wait()); kill_=lambda: (b.kill(),b.wait())
elif which=='opencode1':
    def session():
        p=subprocess.Popen([program,'run','wait please'],cwd=cwd,env=env(home),stdin=subprocess.DEVNULL,stdout=open(home+'/out','ab'),stderr=subprocess.STDOUT); time.sleep(4); return p
    
    def count(): return sum(x['turns']>0 for x in json.loads(subprocess.run([B,'--once'],env={'HOME':home,'PATH':'/usr/bin:/bin'},capture_output=True,text=True).stdout)['sessions'])
    a=session(); b=session(); e=time.time()+70
    while count()<2 and time.time()<e: time.sleep(.5)
    quit_=lambda: (a.send_signal(2),a.wait()); kill_=lambda: (b.kill(),b.wait())
else:
    def session():
        t=Tui(cmd,home,cwd); t.wait(lambda x:'Ask' in x,30); time.sleep(2)
        global seen
        for _ in range(4):
            t.send('hello there'); time.sleep(1.5); t.send('\r'); e=time.time()+9
            while time.time()<e:
                n=json.loads(subprocess.run([B,'--once'],env={'HOME':home,'PATH':'/usr/bin:/bin'},capture_output=True,text=True).stdout)['sessions']
                if len(n)>seen: seen=len(n); time.sleep(2); return t
                time.sleep(.5)
        print('no answer on screen:\n'+t.text()); sys.exit(1)
    idle=Tui(cmd,home,cwd); idle.wait(lambda x:'Ask' in x,30); time.sleep(1)
    a=session(); b=session()
    def quit_():
        a.send('\x03'); time.sleep(.4); a.send('\x03'); e=time.time()+8
        while a.alive() and time.time()<e: time.sleep(.05)
        if a.alive(): a.send('/exit\r'); time.sleep(2); print('needed /exit; alive:',a.alive())
    kill_=lambda: (b.kill(),time.sleep(.05),b.alive())
j=subprocess.Popen([B,'--json'],env={'HOME':home,'PATH':'/usr/bin:/bin'},stdout=subprocess.PIPE,text=True)
try:
    r,s=until(lambda s:len(open_(s))==2); print(which,'| two open:',r,s)
    quit_(); r,s=until(lambda s:len(open_(s))==1); print(which,'| first quit:',r,s)
    kill_(); r,s=until(lambda s:len(s)==2 and not open_(s)); print(which,'| second killed:',r,s)
finally:
    j.kill()
    if which in ('codex','opencode'): idle.kill()
    out=subprocess.run(['pgrep','-f','serve --service|app-server'],capture_output=True,text=True).stdout.split()
    for p in out:
        try:
            if f'HOME={home}' in open(f'/proc/{p}/environ').read(): print(which,'| background server was still running, now stopped'); os.kill(int(p),15)
        except OSError: pass
    time.sleep(1); shutil.rmtree(home,ignore_errors=True)
