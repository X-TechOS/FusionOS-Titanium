"""Fusion Platinum: Qt desktop, with the previous MiniOS workspace bundled."""
import sys, os, json, subprocess, shutil, platform, urllib.parse
from pathlib import Path
# Legacy workspace is bundled below; it is launched only on request.
import tkinter as tk
from tkinter import ttk, simpledialog, messagebox
import json, time, platform, posixpath, shlex, ast, operator
from pathlib import Path
import urllib.request, urllib.parse, threading, queue
import subprocess, sys, importlib.util

BG='#090f20'; PANEL='#172337'; FG='#e5edf9'
STORE=Path.home()/'.minios2.json'
class MiniOS:
    def __init__(self, root):
        self.root=root; root.title('MiniOS 6.0 | Fusion Linux'); root.geometry('1240x820'); root.configure(bg=BG)
        self.installed=set(); self.files={'/home/welcome.txt':'Welcome to MiniOS 2.0!'}; self.dirs={'/','/home','/tmp'}
        try:
            data=json.loads(STORE.read_text(encoding='utf-8'))
            files, dirs = data['files'], data['dirs']
            if not isinstance(files, dict) or not all(isinstance(k,str) and isinstance(v,str) for k,v in files.items()) or not isinstance(dirs,list) or not all(isinstance(d,str) for d in dirs): raise ValueError('Invalid storage')
            self.files=files; self.dirs=set(dirs)|{'/','/home','/tmp'}
            packages=data.get('packages',[])
            if isinstance(packages,list): self.installed={x for x in packages if isinstance(x,str)}
        except (OSError, ValueError, KeyError, TypeError): pass
        self.dirs.update({'/etc','/usr','/usr/bin','/var','/var/log','/bin','/home/guest'})
        self.files['/etc/os-release']='NAME=MiniOS Fusion\nVERSION=6.0\nID=minios'
        self.files.setdefault('/etc/passwd','guest:x:1000:1000:Guest:/home/guest:/bin/fusion')
        self.boot_time=time.monotonic(); self.tasks={}; self.pid=0; self.ram=[False]*64; self.theme=BG
        root.option_add('*Background', PANEL)
        root.option_add('*Font', ('Segoe UI', 10))
        root.option_add('*Button.relief', 'flat')
        root.option_add('*Button.padX', 9)
        root.option_add('*Button.padY', 5)
        root.option_add('*Foreground', FG)
        root.option_add('*Button.activeBackground', '#367bf0')
        root.option_add('*Button.activeForeground', 'white')
        root.option_add('*Entry.insertBackground', FG)
        root.option_add('*Text.insertBackground', FG)
        root.option_add('*Listbox.selectBackground', '#367bf0')
        self.apps={'Terminal':self.terminal,'Files':self.explorer,'Notepad':self.editor,'Calculator':self.calculator,'Task Manager':self.tasks_app,'Memory':self.memory,'Settings':self.settings,'Paint':self.paint,'System Monitor':self.monitor}
        self.glyphs=dict(zip(self.apps,['>_','▰','▤','+','≡','▦','⚙','✎','⌁']))
        self.apps['Store']=self.virtual_store_app; self.apps['Windows Store']=self.store_app; self.glyphs['Store']='▣'; self.glyphs['Windows Store']='⊞'
        self.catalog={'clock':('Clock','Live digital clock',self.clock_app,'◷'),'notes':('Quick Notes','Persistent scratchpad',self.notes_app,'▤'),'converter':('Converter','Convert Celsius and Fahrenheit',self.converter_app,'↔')}
        self.apps['Browser']=self.internet_app; self.glyphs['Browser']='◎'; self.browser_processes=[]
        self.remote={'alice':('Alice in Wonderland','Public-domain ebook','https://www.gutenberg.org/files/11/11-0.txt'),'sherlock':('Sherlock Holmes','Public-domain ebook','https://www.gutenberg.org/files/1661/1661-0.txt')}
        self.dirs.add('/packages')
        for key,(name,desc,url) in self.remote.items():
            self.catalog[key]=(name,desc,lambda k=key:self.editor('/packages/'+k+'.txt'),'▤')
        self.installed.intersection_update(self.catalog); self.installed.difference_update(k for k in self.remote if '/packages/'+k+'.txt' not in self.files); self.sync_packages()
        self.desktop=tk.Frame(root,bg=BG); self.desktop.pack(fill='both',expand=True)
        self.wall=tk.Canvas(self.desktop,bg=BG,highlightthickness=0); self.wall.pack(fill='both',expand=True)
        self.menu_open=False; self.menu_filter=''; self.search=None
        self.bar=tk.Frame(root,bg='#111b2b',height=38); self.bar.pack(side='bottom',fill='x')
        self.clock=tk.Label(self.bar,bg='#111b2b',fg=FG); self.clock.pack(side='right',padx=12)
        self.wall.bind('<Configure>',self.wallpaper)
        root.protocol('WM_DELETE_WINDOW',self.shutdown); self.tick()
        root.bind('<Control-Alt-t>',lambda e:self.terminal())
        root.bind('<Escape>',lambda e:self.close_menu())
        root.minsize(760,520)
    def rounded(self,x,y,w,h,r,fill,tag=None):
        r=min(r,w/2,h/2)
        return self.wall.create_polygon(x+r,y,x+w-r,y,x+w,y,x+w,y+r,x+w,y+h-r,x+w,y+h,x+w-r,y+h,x+r,y+h,x,y+h,x,y+h-r,x,y+r,x,y,smooth=True,splinesteps=24,fill=fill,outline='',tags=(tag,) if tag else ())
    def tile(self,x,y,w,h,label,fn,glyph='',fill='#203650',tag=None):
        c=self.wall; tag=tag or 'tile'+str(len(c.find_all()))
        shape=self.rounded(x,y,w,h,14,fill,tag)
        if glyph:
            c.create_text(x+w/2,y+h*.35,text=glyph,fill='#8dc5ff',font=('Segoe UI',19,'bold'),tags=tag)
            c.create_text(x+w/2,y+h*.76,text=label,fill=FG,font=('Segoe UI',10),tags=tag)
        else:c.create_text(x+w/2,y+h/2,text=label,fill=FG,font=('Segoe UI',10,'bold'),tags=tag)
        c.tag_bind(tag,'<Button-1>',lambda e:fn())
        c.tag_bind(tag,'<Enter>',lambda e:(c.itemconfigure(shape,fill='#36577c'),c.configure(cursor='hand2')))
        c.tag_bind(tag,'<Leave>',lambda e:(c.itemconfigure(shape,fill=fill),c.configure(cursor='')))
    def close_menu(self):
        if self.menu_open:
            self.menu_open=False; self.wallpaper()
    def toggle_menu(self):
        self.menu_open=not self.menu_open; self.menu_filter=''; self.wallpaper()
    def launch(self,fn):
        self.close_menu(); fn()
    def wallpaper(self,event=None):
        c=self.wall
        if self.search is not None:self.search.destroy(); self.search=None
        c.delete('all'); c.configure(bg=self.theme,cursor=''); w=c.winfo_width(); h=c.winfo_height()
        if w<100 or h<100:return
        # Layered midnight gradient and luminous ribbons.
        for y in range(0,h,3):
            t=y/max(h,1); color='#%02x%02x%02x'%(int(9+9*t),int(15+16*t),int(32+23*t))
            c.create_rectangle(0,y,w,y+3,fill=color,outline='')
        for pts,color in [([(.25,1.2),(.38,.2),(.85,-.3),(1.2,.12),(.95,.53),(.6,.57),(.4,1.2)],'#172e51'), ([(.38,1.2),(.55,.25),(.92,-.1),(1.2,.05),(1.1,.45),(.76,.56),(.58,1.2)],'#244d80'), ([(.6,1.2),(.69,.58),(.98,.24),(1.2,.15),(1.2,.55),(.94,.78),(.86,1.2)],'#11243e')]:
            c.create_polygon(*[v for x,y in pts for v in (x*w,y*h)],fill=color,outline='',smooth=True,splinesteps=48)
        c.create_text(w-28,24,text='FUSION  /  SIGNATURE EDITION',anchor='ne',fill='#a9c7e8',font=('Segoe UI',10,'bold'))
        c.create_text(w*.72,h*.35,text='MiniOS',font=('Segoe UI',52,'bold'),fill=FG)
        c.create_text(w*.72,h*.45,text='S I G N A T U R E   •   6.0',font=('Segoe UI',13),fill='#92caff')
        for i,name in enumerate(list(self.apps)[:12]):
            self.tile(22+(i//4)*112,22+(i%4)*85,102,76,name,lambda n=name:self.launch(self.apps[n]),self.glyphs.get(name,'◇'),fill='#172a43')
        self.rounded(w-270,h-182,246,94,18,'#14263e')
        c.create_text(w-250,h-162,text='SYSTEM OVERVIEW',anchor='w',fill='#8dc5ff',font=('Segoe UI',10,'bold'))
        c.create_text(w-250,h-137,text=f'{len(self.installed)} packages  •  {len(self.files)} files',anchor='w',fill=FG,font=('Segoe UI',11))
        c.create_text(w-250,h-114,text='Virtual workspace',anchor='w',fill='#a9c7e8',font=('Segoe UI',10))
        self.rounded(14,h-68,w-28,56,23,'#0b1424')
        self.tile(24,h-60,92,40,'⊞  Start',self.toggle_menu,fill='#28558a')
        for i,name in enumerate(['Terminal','Files','Browser','Store','Settings']):
            self.tile(124+i*76,h-60,70,40,self.glyphs[name],lambda n=name:self.launch(self.apps[n]))
        c.create_text(w-32,h-40,text='FUSION  •  Desktop',anchor='e',fill='#a9c7e8',font=('Segoe UI',10))
        if self.menu_open:self.draw_menu(w,h)
    def draw_menu(self,w,h):
        c=self.wall; x=18; y=max(8,h-480); mw=min(590,w-36)
        self.rounded(x,y,mw,400,24,'#17263b','menu')
        c.create_text(x+20,y+22,text='Applications',anchor='w',fill=FG,font=('Segoe UI',17,'bold'))
        self.search=tk.Entry(c,bg='#263b56',fg=FG,insertbackground=FG,relief='flat',font=('Segoe UI',12)); self.search.insert(0,self.menu_filter)
        c.create_window(x+20,y+48,window=self.search,anchor='nw',width=mw-40,height=30)
        def filter_apps(e):
            self.menu_filter=self.search.get(); self.menu_tiles(x,y,mw)
        self.search.bind('<KeyRelease>',filter_apps); self.search.focus_set()
        self.menu_tiles(x,y,mw)
        self.tile(x+20,y+360,100,34,'Restart',lambda:self.launch(self.restart))
        self.tile(x+128,y+360,100,34,'Shutdown',self.shutdown)
    def menu_tiles(self,x,y,mw):
        c=self.wall
        for tag in getattr(self,'filter_tags',[]):c.delete(tag)
        self.filter_tags=[]; names=[n for n in self.apps if self.menu_filter.lower() in n.lower()]
        tw=(mw-64)/4
        for i,n in enumerate(names):
            tag='filter'+str(i); self.filter_tags.append(tag)
            self.tile(x+20+(i%4)*(tw+8),y+88+(i//4)*53,tw,49,n,lambda n=n:self.launch(self.apps[n]),self.glyphs[n],tag=tag)
    def tick(self):
        self.clock.config(text=time.strftime('%a %H:%M:%S')); self.root.after(1000,self.tick)
    def save(self):
        try:
            temp=STORE.with_suffix('.tmp'); temp.write_text(json.dumps({'files':self.files,'dirs':sorted(self.dirs),'packages':sorted(self.installed)})); temp.replace(STORE)
        except OSError as e: messagebox.showerror('Storage',str(e))
    def window(self,name,size):
        w=tk.Toplevel(self.root); w.title(name); w.geometry(size); w.configure(bg=PANEL); self.pid+=1; pid=self.pid
        b=tk.Button(self.bar,text=name,command=lambda:(w.deiconify(),w.lift())); b.pack(side='left')
        self.tasks[pid]=(name,w,b)
        def cleanup(e):
            if e.widget==w:
                self.tasks.pop(pid,None); b.destroy()
        w.bind('<Destroy>',cleanup); return w
    def restart(self):
        self.close_browsers()
        self.boot_time=time.monotonic()
        for _,w,_ in list(self.tasks.values()): w.destroy()
        self.ram=[False]*64; self.pid=0; self.save()
    def shutdown(self): self.close_browsers(); self.save(); self.root.destroy()
    def path(self,cwd,p): return '/'+posixpath.normpath(posixpath.join(cwd,p)).lstrip('/')
    def put(self,p,s):
        if p in self.dirs or posixpath.dirname(p) not in self.dirs: raise ValueError('Invalid file path or missing parent directory')
        self.files[p]=s; self.save()
    def terminal(self):
        w=self.window('Terminal','820x520'); w.configure(bg='#10151f')
        out=tk.Text(w,bg='#10151f',fg=FG,font=('Consolas',12),state='disabled',wrap='word'); out.pack(fill='both',expand=True)
        for tag,color in [('ok','#dce6f5'),('error','#ff9090'),('prompt','#67a9ff')]: out.tag_config(tag,foreground=color)
        line=tk.Frame(w,bg='#10151f'); line.pack(fill='x'); prompt=tk.Label(line,bg='#10151f',fg='#67a9ff',font=('Consolas',12)); prompt.pack(side='left')
        entry=tk.Entry(line,bg='#182532',fg=FG,insertbackground=FG,font=('Consolas',12)); entry.pack(side='left',fill='x',expand=True); entry.focus_set()
        cwd='/home/guest'; history=[]; index=0; env={'USER':'guest','HOME':'/home/guest','SHELL':'/bin/fusion','PATH':'/usr/bin:/bin','OS':'MiniOS'}; aliases={'ll':'ls -l','la':'ls -a','cls':'clear'}
        commands='help pwd cd ls mkdir touch write cat rm tree grep echo clear history alias export env neofetch info ps kill mem alloc free open date whoami reboot shutdown pkg apt store internet browse uname hostname id uptime head tail wc cp mv rmdir man exit'.split()
        def log(s,tag='ok'):
            out.config(state='normal'); out.insert('end',str(s)+'\n',tag); out.see('end'); out.config(state='disabled')
        def neofetch():
            logo = [
                "          /\\          ",
                "         /  \\         ",
                "    ____/ /\\ \\____    ",
                "   / ___ /  \\ ___ \\   ",
                "  / /   / /\\ \\   \\ \\  ",
                " /_/   /_/  \\_\\   \\_\\ ",
                " \\ \\   \\ \\  / /   / / ",
                "  \\ \\___\\ \\/ /___/ /  ",
                "   \\______\\/______/   ",
                "       F U S I O N    "
            ]
            elapsed=int(time.monotonic()-self.boot_time)
            hours,rem=divmod(elapsed,3600); minutes,seconds=divmod(rem,60)
            used=sum(self.ram)
            fields=[('OS','MiniOS 6.0 Fusion'),('Host',platform.system()+' '+platform.release()),('Arch',platform.machine()),('Uptime',f'{hours}h {minutes}m {seconds}s'),('Shell','FusionShell 6.0'),('Desktop','Tkinter / Fusion'),('Python',platform.python_version()),('Display',f'{w.winfo_screenwidth()} x {w.winfo_screenheight()}'),('Apps',str(len(self.tasks))),('Files',str(len(self.files))),('Packages',str(len(self.installed))),('Virtual RAM',f'{used*8} / 512 B ({used/64:.0%})')]
            out.config(state='normal')
            out.insert('end','\n')
            rows=[('',env['USER']+'@minios'),('', '-'*20)]+fields
            for i,(label,value) in enumerate(rows):
                out.insert('end',(logo[i] if i<len(logo) else '').ljust(25),'fetch_logo')
                if label: out.insert('end',label+': ','fetch_label')
                out.insert('end',value+'\n','ok' if label else 'fetch_label')
            out.insert('end',' '*25+'['+'#'*(used//4)+'.'*(16-used//4)+']\n','fetch_logo')
            out.insert('end',' '*25)
            for i in range(8): out.insert('end','    ',f'fetch_color{i}')
            out.insert('end','\n\n'); out.see('end'); out.config(state='disabled')
        out.tag_config('fetch_logo',foreground='#67a9ff')
        out.tag_config('fetch_label',foreground='#8dc5ff',font=('Consolas',12,'bold'))
        for i,color in enumerate(['#334155','#ef6464','#64d99a','#e8c66a','#478cf5','#ba83e8','#55c9db','#e2e8f0']):
            out.tag_config(f'fetch_color{i}',background=color)
        def update(): prompt.config(text=f'┌──(guest㉿minios)-[{cwd}]\n└─$ ')
        def execute(event=None):
            nonlocal cwd,index
            raw=entry.get().strip(); entry.delete(0,'end')
            if not raw:return
            history.append(raw); index=len(history); log(f'┌──(guest㉿minios)-[{cwd}]\n└─$ {raw}','prompt')
            try:
                a=shlex.split(raw); c=a.pop(0).lower()
                if c in aliases:
                    expansion=shlex.split(aliases[c]); c=expansion.pop(0); a=expansion+a
                a=[env.get(x[1:],x) if x.startswith('$') else x for x in a]
                p=lambda i=0:self.path(cwd,a[i]); need=lambda n:len(a)>=n
                if c=='help': log('Commands: '+', '.join(commands)+'\nwrite FILE TEXT | grep TEXT FILE | alias NAME COMMAND | export KEY=VALUE | open APP\nUp/Down: history   Tab: completion   Ctrl+L: clear')
                elif c in ('pkg','apt'):self.package_async(a,lambda msg:log(msg) if w.winfo_exists() else None)
                elif c=='internet':self.internet_app()
                elif c=='browse':self.browse(a[0])
                elif c=='store':self.virtual_store_app()
                elif c=='pwd':log(cwd)
                elif c=='cd':
                    dest=self.path(cwd,a[0].replace('~',env['HOME'],1) if a[0].startswith('~') else a[0]) if a else env['HOME']
                    if dest not in self.dirs:raise ValueError('Directory not found')
                    cwd=dest; update()
                elif c=='ls':
                    flags=''.join(x[1:] for x in a if x.startswith('-')); paths=[x for x in a if not x.startswith('-')]
                    dest=self.path(cwd,paths[0]) if paths else cwd
                    if dest not in self.dirs:raise ValueError('Directory not found')
                    items=sorted(x for x in set(self.files)|self.dirs if x!='/' and posixpath.dirname(x)==dest and ('a' in flags or not posixpath.basename(x).startswith('.')))
                    log(('\n' if 'l' in flags else '  ').join((('d' if x in self.dirs else '-')+'rw------- guest '+str(len(self.files.get(x,'')))+' ' if 'l' in flags else '')+posixpath.basename(x)+('/' if x in self.dirs else '') for x in items) or '(empty)')
                elif c=='mkdir':
                    dest=p()
                    if dest in self.files or posixpath.dirname(dest) not in self.dirs:raise ValueError('Invalid directory')
                    self.dirs.add(dest); self.save()
                elif c=='touch':self.put(p(),self.files.get(p(),''))
                elif c=='write':self.put(p(),' '.join(a[1:])); log('Saved')
                elif c=='cat':log(self.files[p()])
                elif c=='rm':
                    dest=p()
                    if dest in self.files:del self.files[dest]
                    elif dest not in ('/','/home','/home/guest','/tmp','/etc','/usr','/usr/bin','/bin','/var','/var/log','/packages') and dest in self.dirs and not any(x.startswith(dest+'/') for x in set(self.files)|self.dirs):self.dirs.remove(dest)
                    else:raise ValueError('Missing, protected or nonempty path')
                    self.save()
                elif c=='tree':
                    dest=p() if a else cwd
                    if dest not in self.dirs:raise ValueError('Directory not found')
                    log(dest); prefix=dest.rstrip('/')+'/'
                    for x in sorted(set(self.files)|self.dirs):
                        if x.startswith(prefix) and x!=dest:log('  '*x[len(prefix):].count('/')+'- '+posixpath.basename(x)+('/' if x in self.dirs else ''))
                elif c=='grep':log('\n'.join(s for s in self.files[p(1)].splitlines() if a[0] in s) or '(no matches)')
                elif c=='echo':
                    if '>' in a or '>>' in a:
                        token='>>' if '>>' in a else '>'; i=a.index(token)
                        if len(a)!=i+2:raise ValueError('Usage: echo TEXT > FILE')
                        dest=p(i+1); self.put(dest,(self.files.get(dest,'') if token=='>>' else '')+' '.join(a[:i])+'\n')
                    else:log(' '.join(a))
                elif c=='clear':out.config(state='normal'); out.delete('1.0','end'); out.config(state='disabled')
                elif c=='history':log('\n'.join(f'{i+1}  {x}' for i,x in enumerate(history)))
                elif c=='alias':
                    if len(a)>1: aliases[a[0]]=shlex.join(a[1:])
                    elif a:log(aliases.get(a[0],'Alias not found'))
                    else:log(str(aliases))
                elif c=='export':k,v=a[0].split('=',1); env[k]=v
                elif c=='env':log('\n'.join(f'{k}={v}' for k,v in env.items()))
                elif c in ('neofetch','info'):neofetch()
                elif c=='ps':log('0 kernel\n'+'\n'.join(f'{i} {v[0]}' for i,v in self.tasks.items()))
                elif c=='kill':
                    pid=int(a[0])
                    if pid==0:raise ValueError('Kernel is protected')
                    if pid not in self.tasks:raise ValueError('Process not found')
                    self.tasks[pid][1].destroy()
                elif c=='mem':log(''.join('#' if x else '.' for x in self.ram)+f'\n{sum(self.ram)}/64 slots used')
                elif c=='alloc':
                    n=int(a[0]); free=[i for i,x in enumerate(self.ram) if not x]
                    if not 0<n<=len(free):raise ValueError('Allocation failed')
                    for i in free[:n]:self.ram[i]=True
                    log(str(free[:n]))
                elif c=='free':
                    i=int(a[0]);
                    if not 0<=i<64:raise ValueError('Invalid slot')
                    self.ram[i]=False
                elif c=='open':
                    fn=next((fn for name,fn in self.apps.items() if name.lower()==' '.join(a).lower()),None)
                    if fn is None:raise ValueError('Application not found')
                    fn()
                elif c=='uname':log('MiniOS 6.0 Fusion virtual kernel '+platform.machine() if a else 'MiniOS')
                elif c=='hostname':log('minios')
                elif c=='id':log('uid=1000(guest) gid=1000(guest) [virtual identity]')
                elif c=='uptime':log(f'{int(time.monotonic()-self.boot_time)} seconds since virtual boot')
                elif c in ('head','tail','wc'):
                    content=self.files[p()]; lines=content.splitlines()
                    log('\n'.join(lines[:10] if c=='head' else lines[-10:]) if c!='wc' else f'{len(lines)} {len(content.split())} {len(content.encode())} {a[0]}')
                elif c in ('cp','mv'):
                    src,dst=p(),p(1)
                    if dst in self.dirs:dst=self.path(dst,posixpath.basename(src))
                    if src!=dst:
                        self.put(dst,self.files[src])
                        if c=='mv':del self.files[src]; self.save()
                elif c=='rmdir':
                    dest=p()
                    if dest in ('/','/home','/home/guest','/etc','/usr','/usr/bin','/bin','/var','/var/log','/tmp','/packages') or dest not in self.dirs or any(x.startswith(dest+'/') for x in set(self.files)|self.dirs):raise ValueError('Protected, missing or nonempty directory')
                    self.dirs.remove(dest); self.save()
                elif c=='man':log('Built-in commands: '+', '.join(commands)+'\nUse help for syntax. No host shell execution.')
                elif c=='exit':w.destroy()
                elif c=='date':log(time.ctime())
                elif c=='whoami':log(env['USER'])
                elif c=='reboot':self.restart()
                elif c=='shutdown':self.shutdown()
                else:raise ValueError('Unknown command: '+c)
            except IndexError:log('Error: missing command arguments','error')
            except KeyError:log('Error: file or entry not found','error')
            except (ValueError,StopIteration,OSError) as e:log('Error: '+str(e),'error')
        def recall(delta):
            nonlocal index
            index=max(0,min(len(history),index+delta)); entry.delete(0,'end'); entry.insert(0,history[index] if index<len(history) else ''); return 'break'
        def complete(e):
            raw=entry.get(); parts=raw.split(' '); prefix=parts[-1]
            options=commands+list(aliases) if len(parts)==1 else [posixpath.basename(x) for x in set(self.files)|self.dirs if posixpath.dirname(x)==cwd]
            matches=sorted(set(x for x in options if x.startswith(prefix)))
            if len(matches)==1:entry.delete(0,'end'); entry.insert(0,' '.join(parts[:-1]+matches)+' ')
            elif matches:log('  '.join(matches))
            return 'break'
        def clear(e):out.config(state='normal'); out.delete('1.0','end'); out.config(state='disabled'); return 'break'
        entry.bind('<Return>',execute); entry.bind('<Up>',lambda e:recall(-1)); entry.bind('<Down>',lambda e:recall(1)); entry.bind('<Tab>',complete); entry.bind('<Control-l>',clear)
        update(); log('FusionShell 6.0 | isolated virtual shell — type help to begin')
    def sync_packages(self):
        for key,(name,desc,fn,glyph) in self.catalog.items():
            if key in self.installed:
                self.apps[name]=fn; self.glyphs[name]=glyph
            else:
                self.apps.pop(name,None); self.glyphs.pop(name,None)
    def package_command(self,args):
        action=args[0].lower() if args else 'help'
        if action in ('list','search'):
            query=' '.join(args[1:]).lower() if action=='search' else ''
            return '\n'.join(f'{k}  1.0  [{"installed" if k in self.installed else "available"}]  {v[1]}' for k,v in self.catalog.items() if query in (k+' '+v[1]).lower()) or 'No matching packages'
        if action=='update':return 'Built-in catalog ready. Use the asynchronous updater to check internet access.'
        if action in ('install','remove','launch'):
            if len(args)!=2 or args[1].lower() not in self.catalog:raise ValueError('Specify a package from pkg list')
            key=args[1].lower(); name,_,fn,_=self.catalog[key]
            if action=='launch':
                if key not in self.installed:raise ValueError('Package is not installed')
                fn(); return 'Launched '+name
            if action=='install':
                if key in self.remote and '/packages/'+key+'.txt' not in self.files:raise ValueError('Download required')
                self.installed.add(key)
            else:
                self.installed.discard(key)
                if key in self.remote:self.files.pop('/packages/'+key+'.txt',None)
                for task,w,b in list(self.tasks.values()):
                    if task==name:w.destroy()
            self.sync_packages(); self.save(); self.wallpaper()
            return name+(' installed' if action=='install' else ' removed')
        return 'pkg list | search TEXT | install NAME | remove NAME | launch NAME | update'
    def store_app(self):
        w=self.window('Fusion Store','1050x740')
        w.configure(bg='#101827')
        catalog=[('VLC Media Player','VideoLAN.VLC','Entertainment','Play videos and music','▶','#b65c23'),('7-Zip','7zip.7zip','Utilities','Compress and extract archives','7z','#526070'),('Notepad++','Notepad++.Notepad++','Developer tools','Edit text and source code','N+','#397d50'),('Visual Studio Code','Microsoft.VisualStudioCode','Developer tools','Code editor for your projects','<>','#2475b8'),('LibreOffice','TheDocumentFoundation.LibreOffice','Productivity','Documents, spreadsheets and presentations','L','#35865c'),('GIMP','GIMP.GIMP.3','Creativity','Image editing and design','G','#806451'),('Audacity','Audacity.Audacity','Entertainment','Record and edit audio','♫','#555db1'),('Blender','BlenderFoundation.Blender','Creativity','Create 3D art and animation','B','#b76a30'),('Paint.NET','dotPDN.PaintDotNet','Creativity','Photo editing and digital art','P','#367a9a')]
        top=tk.Frame(w,bg='#101827'); top.pack(fill='x',padx=20,pady=12)
        tk.Label(top,text='▣  Fusion Store',font=('Segoe UI',22,'bold'),bg='#101827',fg=FG).pack(side='left')
        query=tk.StringVar(); search=tk.Entry(top,textvariable=query,font=('Segoe UI',12),bg='#26364c',fg=FG,relief='flat'); search.pack(side='right',ipady=7,ipadx=30)
        tk.Label(top,text='Search apps  ',bg='#101827').pack(side='right')
        body=tk.Frame(w,bg='#101827'); body.pack(fill='both',expand=True)
        nav=tk.Frame(body,bg='#172338',width=145); nav.pack(side='left',fill='y'); nav.pack_propagate(False)
        main=tk.Frame(body,bg='#101827'); main.pack(side='left',fill='both',expand=True,padx=12)
        hero=tk.Frame(main,bg='#244b78'); hero.pack(fill='x',pady=(0,10))
        tk.Label(hero,text='Discover your next favorite app',font=('Segoe UI',22,'bold'),bg='#244b78',fg='white').pack(anchor='w',padx=18,pady=(18,3))
        tk.Label(hero,text='Real Windows apps • Powered by WinGet',bg='#244b78',fg='#dce6f5').pack(anchor='w',padx=18,pady=(0,18))
        canvas=tk.Canvas(main,bg='#101827',highlightthickness=0); scroll=ttk.Scrollbar(main,orient='vertical',command=canvas.yview); scroll.pack(side='right',fill='y'); canvas.pack(side='left',fill='both',expand=True); canvas.configure(yscrollcommand=scroll.set)
        cards=tk.Frame(canvas,bg='#101827'); item=canvas.create_window((0,0),window=cards,anchor='nw'); cards.bind('<Configure>',lambda e:canvas.configure(scrollregion=canvas.bbox('all'))); canvas.bind('<Configure>',lambda e:canvas.itemconfigure(item,width=e.width))
        footer=tk.Frame(w,bg='#172338'); footer.pack(fill='x',padx=12,pady=8)
        status=tk.StringVar(value='Choose an app to get started.'); tk.Label(footer,textvariable=status,wraplength=900,bg='#172338').pack(anchor='w',padx=8)
        progress=ttk.Progressbar(footer,mode='indeterminate'); progress.pack(fill='x',padx=8,pady=4)
        output=tk.Text(footer,height=4,bg='#10151f',fg=FG,wrap='word'); output.pack(fill='x',padx=8,pady=4)
        events=queue.Queue(); busy=False; category='Home'; buttons=[]
        def run(action,row=None):
            nonlocal busy
            if busy:return
            import shutil
            exe=shutil.which('winget') if platform.system()=='Windows' else None
            if not exe:status.set('Windows with Microsoft App Installer (WinGet) is required.');return
            args=[action]; destination=None
            if row:
                name,ident,*_=row
                if action in ('install','download','upgrade','uninstall') and not messagebox.askyesno('Confirm',f'{action.title()} {name} on this Windows computer?',parent=w):return
                args+=['--id',ident,'--exact','--source','winget']
                if action=='download':
                    from tkinter import filedialog
                    destination=filedialog.askdirectory(parent=w,initialdir=str(Path.home()/'Downloads'),title='Choose installer download folder')
                    if not destination:return
                    args+=['--download-directory',destination]
            busy=True; status.set('Working... follow any Windows prompts.'); output.delete('1.0','end'); progress.start(12)
            for b in buttons:b.configure(state='disabled')
            def worker():
                try:
                    with subprocess.Popen([exe,*args],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)) as p:
                        for line in p.stdout:events.put(('line',line))
                        events.put(('done',(p.wait(),destination)))
                except Exception as e:events.put(('line',str(e)+'\n')); events.put(('done',(-1,None)))
            threading.Thread(target=worker,daemon=True).start()
        def refresh(*_):
            for child in cards.winfo_children():child.destroy()
            buttons.clear()
            rows=[r for r in catalog if (category=='Home' or category==r[2]) and query.get().casefold() in ' '.join(r[:4]).casefold()]
            for i,row in enumerate(rows):
                name,ident,cat,desc,glyph,color=row
                card=tk.Frame(cards,bg='#202e43',padx=12,pady=10); card.grid(row=i//2,column=i%2,sticky='nsew',padx=5,pady=5)
                tk.Label(card,text=glyph,font=('Segoe UI',24,'bold'),bg=color,fg='white',width=4,height=2).pack(anchor='w')
                tk.Label(card,text=name,font=('Segoe UI',14,'bold'),bg='#202e43',fg=FG).pack(anchor='w',pady=(7,0))
                tk.Label(card,text=desc,bg='#202e43',wraplength=260,justify='left').pack(anchor='w')
                tk.Label(card,text=cat+'  •  Free',bg='#202e43',fg='#a4c5e9').pack(anchor='w',pady=4)
                actions=tk.Frame(card,bg='#202e43'); actions.pack(fill='x')
                for label,action in [('Get','install'),('Download installer','download'),('Details','show')]:
                    b=tk.Button(actions,text=label,command=lambda a=action,r=row:run(a,r),bg='#367bf0' if action=='install' else '#30445e',fg='white',relief='flat',state='disabled' if busy else 'normal'); b.pack(side='left',padx=(0,4)); buttons.append(b)
            if not rows:tk.Label(cards,text='No matching apps',bg='#101827').pack() if not cards.grid_slaves() else None
            for i in range(2):cards.columnconfigure(i,weight=1,uniform='cards')
        def choose(c):
            nonlocal category
            category=c; refresh(); canvas.yview_moveto(0)
        for c in ['Home','Productivity','Creativity','Entertainment','Developer tools','Utilities']:
            tk.Button(nav,text=c,anchor='w',relief='flat',bg='#172338',command=lambda c=c:choose(c)).pack(fill='x',padx=5,pady=5)
        tk.Button(nav,text='Installed apps',command=lambda:run('list')).pack(fill='x',padx=5,pady=5)
        tk.Button(nav,text='MiniOS catalog',command=self.virtual_store_app).pack(fill='x',padx=5,pady=5)
        query.trace_add('write',refresh); refresh()
        def poll():
            nonlocal busy
            if not w.winfo_exists():return
            while True:
                try:kind,value=events.get_nowait()
                except queue.Empty:break
                if kind=='line':output.insert('end',value); output.see('end')
                else:
                    busy=False; progress.stop(); code,dest=value
                    status.set(('Download completed: '+dest if dest else 'WinGet completed successfully.') if code==0 else f'WinGet returned {code}. See output for details.')
                    for b in buttons:b.configure(state='normal')
            w.after(100,poll)
        def close():
            if busy:messagebox.showinfo('Fusion Store','Wait for the current operation to finish.',parent=w)
            else:w.destroy()
        w.protocol('WM_DELETE_WINDOW',close); poll()
    def virtual_store_app(self):
        w=self.window('Fusion Store','800x680')
        tk.Label(w,text='Fusion Store',font=('Segoe UI',25,'bold'),fg='#8dc5ff').pack(pady=(18,4))
        tk.Label(w,text='Built-in apps + downloadable public-domain books').pack()
        query=tk.StringVar(); tk.Entry(w,textvariable=query,font=('Segoe UI',12)).pack(fill='x',padx=20,pady=12)
        panel=tk.Frame(w); panel.pack(fill='both',expand=True,padx=20)
        status=tk.Label(w,text='Choose an application'); status.pack(pady=10)
        def act(action,key):
            def done(msg):
                if w.winfo_exists():status.config(text=msg); refresh()
            status.config(text='Working...'); self.package_async([action,key],done)
        def refresh(*args):
            for child in panel.winfo_children():child.destroy()
            for key,(name,desc,fn,glyph) in self.catalog.items():
                if query.get().lower() not in (name+' '+desc).lower():continue
                row=tk.Frame(panel,bg='#263b56'); row.pack(fill='x',pady=5)
                tk.Label(row,text=glyph,font=('Segoe UI',22),bg='#263b56',fg='#8dc5ff').pack(side='left',padx=12)
                tk.Label(row,text=name+'\n'+desc,justify='left',bg='#263b56').pack(side='left',pady=10)
                actions=[('Launch','launch'),('Remove','remove')] if key in self.installed else [('Install','install')]
                for label,action in actions:tk.Button(row,text=label,command=lambda a=action,k=key:act(a,k)).pack(side='right',padx=5)
        tk.Button(w,text='Check repository connection',command=lambda:self.package_async(['update'],lambda msg:status.config(text=msg) if w.winfo_exists() else None)).pack(pady=4)
        query.trace_add('write',refresh); refresh()
    def close_browsers(self):
        for proc in self.browser_processes:
            if proc.poll() is None:
                proc.terminate()
        self.browser_processes.clear()
    def browse(self,url):
        if importlib.util.find_spec('PySide6') is None:
            messagebox.showerror('Fusion Browser','Install the browser engine in Windows CMD:\npy -m pip install PySide6')
            return
        self.browser_processes=[p for p in self.browser_processes if p.poll() is None]
        try:
            proc=subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'--browser',url])
            self.browser_processes.append(proc)
        except OSError as e:
            messagebox.showerror('Fusion Browser',str(e))
    def internet_app(self):
        self.browse('https://www.wikipedia.org')
    def package_async(self,args,done):
        action=args[0].lower() if args else 'help'
        key=args[1].lower() if len(args)==2 else ''
        download=action=='install' and key in self.remote and key not in self.installed
        if not download and action!='update':
            try:done(self.package_command(args))
            except ValueError as e:done('Error: '+str(e))
            return
        result=queue.Queue()
        url=self.remote[key][2] if download else 'https://www.gutenberg.org/'
        def worker():
            try:
                req=urllib.request.Request(url,headers={'User-Agent':'MiniOS-Fusion/4.2'})
                with urllib.request.urlopen(req,timeout=15) as response:
                    if urllib.parse.urlsplit(response.geturl()).scheme!='https':raise ValueError('HTTPS required')
                    data=response.read(2000001 if download else 1)
                    if download:
                        if len(data)>2000000:raise ValueError('Package exceeds size limit')
                        if response.headers.get_content_type()!='text/plain':raise ValueError('Expected a plain text package')
                result.put((True,data.decode('utf-8-sig') if download else 'Repository reachable over HTTPS. Catalog is bundled.'))
            except Exception as e:result.put((False,'Network error: '+str(e)))
        def poll():
            try:ok,value=result.get_nowait()
            except queue.Empty:self.root.after(100,poll); return
            if ok and download:
                try:
                    self.put('/packages/'+key+'.txt',value)
                    value=self.package_command(args)
                except (ValueError,OSError) as e:value='Install failed: '+str(e)
            done(value)
        threading.Thread(target=worker,daemon=True).start(); self.root.after(100,poll)
    def clock_app(self):
        w=self.window('Clock','420x220'); label=tk.Label(w,font=('Consolas',36),fg='#8dc5ff'); label.pack(expand=True)
        timer=[None]
        def tick():
            label.config(text=time.strftime('%H:%M:%S')); timer[0]=w.after(1000,tick)
        def stop(e):
            if e.widget is w and timer[0] is not None:w.after_cancel(timer[0])
        w.bind('<Destroy>',stop,add='+'); tick()
    def notes_app(self):
        w=self.window('Quick Notes','500x350'); t=tk.Text(w,undo=True); t.pack(fill='both',expand=True); t.insert('1.0',self.files.get('/home/quick-notes.txt',''))
        def save():self.put('/home/quick-notes.txt',t.get('1.0','end-1c'))
        tk.Button(w,text='Save notes',command=save).pack(pady=6)
    def converter_app(self):
        w=self.window('Converter','380x240'); e=tk.Entry(w,font=('Segoe UI',18)); e.pack(pady=20); result=tk.Label(w); result.pack()
        def convert(to_f):
            try:
                n=float(e.get()); result.config(text=f'{n*9/5+32:.2f} °F' if to_f else f'{(n-32)*5/9:.2f} °C')
            except ValueError:result.config(text='Enter a number')
        tk.Button(w,text='Celsius to Fahrenheit',command=lambda:convert(True)).pack(pady=5)
        tk.Button(w,text='Fahrenheit to Celsius',command=lambda:convert(False)).pack(pady=5)
    def explorer(self):
        w=self.window('Files','550x420'); box=tk.Listbox(w); box.pack(fill='both',expand=True)
        def refresh():box.delete(0,'end'); [box.insert('end',x) for x in sorted(self.files)]
        def open_file(e=None):
            if box.curselection():self.editor(box.get(box.curselection()[0]))
        tk.Button(w,text='Open',command=open_file).pack(side='left'); tk.Button(w,text='New',command=self.editor).pack(side='left'); tk.Button(w,text='Refresh',command=refresh).pack(side='left'); box.bind('<Double-1>',open_file); refresh()
    def editor(self,name=None):
        w=self.window('Notepad','650x450'); t=tk.Text(w,undo=True); t.pack(fill='both',expand=True); t.insert('1.0',self.files.get(name,''))
        def save(e=None):
            nonlocal name
            if not name:name=simpledialog.askstring('Save','Virtual filename:',parent=w)
            if name:
                name=self.path('/home',name)
                try:self.put(name,t.get('1.0','end-1c')); w.title('Notepad - '+name)
                except ValueError as ex:messagebox.showerror('Save',str(ex),parent=w)
        tk.Button(w,text='Save',command=save).pack(); w.bind('<Control-s>',save)
    def calculator(self):
        w=self.window('Calculator','320x300'); e=tk.Entry(w,font=('Arial',22)); e.pack(fill='x'); panel=tk.Frame(w); panel.pack(fill='both',expand=True)
        ops={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv}
        def calc(n):
            if isinstance(n,ast.Constant) and type(n.value) in (int,float):return n.value
            if isinstance(n,ast.BinOp) and type(n.op) in ops:return ops[type(n.op)](calc(n.left),calc(n.right))
            if isinstance(n,ast.UnaryOp) and isinstance(n.op,ast.USub):return -calc(n.operand)
            raise ValueError()
        def press(k):
            if k=='C':e.delete(0,'end')
            elif k=='=':
                try:
                    s=e.get(); result=calc(ast.parse(s,mode='eval').body) if len(s)<100 else 'Error'
                except Exception:result='Error'
                e.delete(0,'end'); e.insert(0,str(result))
            else:e.insert('end',k)
        for i,k in enumerate('789/456*123-0.=+C()'):
            tk.Button(panel,text=k,command=lambda k=k:press(k)).grid(row=i//4,column=i%4,sticky='nsew')
        for i in range(4):panel.columnconfigure(i,weight=1)
        for i in range(5):panel.rowconfigure(i,weight=1)
    def tasks_app(self):
        w=self.window('Task Manager','420x350'); b=tk.Listbox(w); b.pack(fill='both',expand=True)
        def refresh():b.delete(0,'end'); b.insert('end','0 Kernel'); [b.insert('end',f'{i} {v[0]}') for i,v in self.tasks.items()]
        def stop():
            if b.curselection():
                p=int(b.get(b.curselection()[0]).split()[0]); task=self.tasks.get(p)
                if task:
                    target=task[1]; target.destroy()
                    if target is w:return
                refresh()
        tk.Button(w,text='Refresh',command=refresh).pack(); tk.Button(w,text='End task',command=stop).pack(); refresh()
    def memory(self):
        w=self.window('Memory','520x400'); status=tk.Label(w); status.pack(); panel=tk.Frame(w); panel.pack(); buttons=[]
        def refresh():
            status.config(text=f'{sum(self.ram)*8}/512 virtual bytes')
            for i,b in enumerate(buttons):b.config(bg='#db7777' if self.ram[i] else '#79c99e')
        def toggle(i):self.ram[i]=not self.ram[i]; refresh()
        for i in range(64):
            b=tk.Button(panel,text=str(i),width=5,command=lambda i=i:toggle(i)); b.grid(row=i//8,column=i%8); buttons.append(b)
        tk.Button(w,text='Refresh',command=refresh).pack(); refresh()
    def settings(self):
        w=self.window('Settings','400x300'); tk.Label(w,text='Desktop wallpaper').pack()
        def color(c):self.theme=c; self.desktop.config(bg=c); self.wallpaper()
        for c in [BG,'#243c32','#392d50','#303030']:tk.Button(w,text=c,bg=c,fg=FG,command=lambda c=c:color(c)).pack(fill='x')
        tk.Button(w,text='Restart',command=self.restart).pack(); tk.Button(w,text='Shutdown',command=self.shutdown).pack()
    def paint(self):
        w=self.window('Paint','650x450'); c=tk.Canvas(w,bg='white'); c.pack(fill='both',expand=True); color=['black']; last=[None]
        def draw(e):
            if last[0]:c.create_line(*last[0],e.x,e.y,fill=color[0],width=3,capstyle='round')
            last[0]=(e.x,e.y)
        c.bind('<Button-1>',lambda e:last.__setitem__(0,(e.x,e.y))); c.bind('<B1-Motion>',draw); c.bind('<ButtonRelease-1>',lambda e:last.__setitem__(0,None))
        for k in ['black','red','blue','green']:tk.Button(w,text=k,command=lambda k=k:color.__setitem__(0,k)).pack(side='left')
        tk.Button(w,text='Clear',command=lambda:c.delete('all')).pack(side='left')
    def monitor(self):
        w=self.window('System Monitor','400x250'); l=tk.Label(w,font=('Arial',14)); l.pack(pady=15); p=ttk.Progressbar(w,maximum=64,length=280); p.pack()
        timer=[None]
        def cancel(e):
            if e.widget is w and timer[0] is not None: w.after_cancel(timer[0])
        w.bind('<Destroy>',cancel,add='+')
        def update():
            if not w.winfo_exists():return
            l.config(text=f'Virtual RAM: {sum(self.ram)}/64 slots\nOpen apps: {len(self.tasks)}\nFiles: {len(self.files)}\nHost: {platform.system()}'); p['value']=sum(self.ram); timer[0]=w.after(500,update)
        update()
def run_browser(initial):
    from PySide6.QtCore import QUrl
    from PySide6.QtWidgets import QApplication, QMainWindow, QToolBar, QLineEdit, QLabel
    from PySide6.QtWebEngineWidgets import QWebEngineView
    from PySide6.QtWebEngineCore import QWebEnginePage
    app=QApplication([sys.argv[0]])
    window=QMainWindow(); window.resize(1100,740)
    window.setWindowTitle('Fusion Browser | Signature')
    window.setStyleSheet('QMainWindow,QToolBar,QStatusBar {background:#17263b;color:#dce6f5;} QToolButton {color:#dce6f5;padding:8px;} QLineEdit {background:#263b56;color:white;border:1px solid #456078;border-radius:12px;padding:8px;}')
    view=QWebEngineView(); window.setCentralWidget(view)
    toolbar=QToolBar(); toolbar.setMovable(False); window.addToolBar(toolbar)
    for label,fn in [('Back',view.back),('Forward',view.forward),('Reload',view.reload),('Stop',view.stop)]:
        toolbar.addAction(label,fn)
    home='https://www.wikipedia.org'
    toolbar.addAction('Home',lambda:view.setUrl(QUrl(home)))
    address=QLineEdit(); address.setPlaceholderText('Search or enter a website'); toolbar.addWidget(address)
    status=QLabel('Ready'); window.statusBar().addWidget(status)
    def navigate(text):
        text=text.strip()
        if not text:return
        if '://' not in text and (' ' in text or '.' not in text):
            text='https://www.google.com/search?'+urllib.parse.urlencode({'q':text})
        elif '://' not in text:text='https://'+text
        url=QUrl(text)
        if url.scheme() not in ('http','https') or not url.host():
            status.setText('Enter a valid HTTP or HTTPS address'); return
        view.setUrl(url)
    address.returnPressed.connect(lambda:navigate(address.text()))
    toolbar.addAction('Go',lambda:navigate(address.text()))
    toolbar.addAction('Wikipedia',lambda:navigate('https://www.wikipedia.org'))
    toolbar.addAction('Search',lambda:address.setFocus())
    from PySide6.QtGui import QShortcut, QKeySequence
    shortcut=QShortcut(QKeySequence('Ctrl+L'),window); shortcut.activated.connect(address.setFocus)
    view.urlChanged.connect(lambda url:address.setText(url.toString()))
    view.titleChanged.connect(lambda title:window.setWindowTitle(title+' | Fusion Browser'))
    view.loadProgress.connect(lambda n:status.setText(f'Loading {n}%'))
    view.loadFinished.connect(lambda ok:status.setText('Ready' if ok else 'Page failed to load'))
    window.show(); navigate(initial); return app.exec()


def platinum():
    from PySide6.QtCore import Qt, QTimer, QUrl, QProcess
    from PySide6.QtGui import QPainter, QColor, QLinearGradient, QFont, QKeySequence, QShortcut
    from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QLabel,QPushButton,QLineEdit,QTextEdit,QPlainTextEdit,QListWidget,QFileDialog,QMessageBox,QMdiArea,QMenu,QComboBox,QProgressBar,QTabWidget,QScrollArea,QCheckBox)
    from PySide6.QtWebEngineWidgets import QWebEngineView
    app=QApplication(sys.argv[:1]); app.setFont(QFont('Segoe UI',10))
    settings=Path.home()/'.fusion_platinum.json'
    try: prefs=json.loads(settings.read_text())
    except Exception: prefs={}
    themes={'Midnight':('#101827','#17263b','#79b8ff'),'Graphite':('#17191e','#282c34','#c2c9da'),'Emerald':('#10231f','#19372e','#73dfb1'),'Pearl':('#e5edf7','#ffffff','#2867b2')}
    def theme(name):
        bg,panel,accent=themes[name]; fg='#17263b' if name=='Pearl' else '#edf4ff'
        app.setStyleSheet(f'QWidget{{background:{bg};color:{fg};}} QPushButton,QLineEdit,QComboBox{{background:{panel};border:1px solid {accent};border-radius:9px;padding:8px;}} QPushButton:hover{{background:{accent};color:{bg};}} QTextEdit,QPlainTextEdit,QListWidget{{background:{panel};border:1px solid {panel};border-radius:8px;padding:8px;}} QMdiSubWindow{{background:{panel};}} QTabBar::tab{{padding:9px;background:{panel};}} QTabBar::tab:selected{{border-bottom:2px solid {accent};}}')
        prefs['theme']=name; settings.write_text(json.dumps(prefs))
    theme(prefs.get('theme') if prefs.get('theme') in themes else 'Midnight')
    class Desktop(QMdiArea):
        def paintEvent(self,event):
            p=QPainter(self.viewport()); g=QLinearGradient(0,0,self.width(),self.height()); g.setColorAt(0,QColor('#080f20')); g.setColorAt(1,QColor('#254d79')); p.fillRect(self.viewport().rect(),g); p.setPen(QColor('#a8cfff')); p.setFont(QFont('Segoe UI',32,QFont.Weight.Light)); p.drawText(self.viewport().rect(),Qt.AlignmentFlag.AlignCenter,'FUSION  /  PLATINUM'); p.end()
    win=QMainWindow(); win.setWindowTitle('FusionOS 8 • Platinum'); win.resize(1280,820)
    root=QWidget(); layout=QVBoxLayout(root); win.setCentralWidget(root)
    header=QHBoxLayout(); layout.addLayout(header); title=QLabel('FUSION   /   PLATINUM'); title.setStyleSheet('font-size:22px;font-weight:600'); header.addWidget(title); header.addStretch(); clock=QLabel(); header.addWidget(clock)
    timer=QTimer(win); timer.timeout.connect(lambda:clock.setText(time.strftime('%A  •  %I:%M %p'))); timer.start(1000); clock.setText(time.strftime('%A  •  %I:%M %p'))
    mdi=Desktop(); layout.addWidget(mdi,1); bar=QHBoxLayout(); layout.addLayout(bar); tasks=QHBoxLayout(); layout.addLayout(tasks)
    def button(text,fn,where):
        b=QPushButton(text); b.clicked.connect(lambda checked=False:fn()); where.addWidget(b); return b
    def pane(name,w=780,h=520):
        body=QWidget(); box=QVBoxLayout(body); sub=mdi.addSubWindow(body); sub.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose); sub.setWindowTitle(name); sub.resize(w,h); sub.show(); return body,box,sub
    def browser():
        body,box,sub=pane('Fusion Browser',1000,650); tabs=QTabWidget(); tabs.setTabsClosable(True); box.addWidget(tabs); tabs.tabCloseRequested.connect(lambda i:(tabs.widget(i).deleteLater(),tabs.removeTab(i)))
        def add():
            page=QWidget(); l=QVBoxLayout(page); row=QHBoxLayout(); l.addLayout(row); view=QWebEngineView(); address=QLineEdit(); address.setPlaceholderText('Search or enter a website')
            def go():
                s=address.text().strip(); s=s if '://' in s else ('https://'+s if '.' in s and ' ' not in s else 'https://www.google.com/search?'+urllib.parse.urlencode({'q':s})); u=QUrl(s)
                if u.scheme() in ('http','https') and u.host():view.setUrl(u)
            for label,fn in [('Back',view.back),('Forward',view.forward),('Reload',view.reload),('Home',lambda:view.setUrl(QUrl('https://www.wikipedia.org')))]:button(label,fn,row)
            row.addWidget(address,1); button('Go',go,row); address.returnPressed.connect(go); l.addWidget(view); progress=QProgressBar(); l.addWidget(progress); view.loadProgress.connect(progress.setValue); view.urlChanged.connect(lambda u:address.setText(u.toString())); view.titleChanged.connect(lambda t:tabs.setTabText(tabs.indexOf(page),t[:25])); tabs.addTab(page,'New tab'); tabs.setCurrentWidget(page); view.setUrl(QUrl('https://www.wikipedia.org'))
        button('New tab',add,box); add()
    def notepad():
        body,box,sub=pane('Notepad'); row=QHBoxLayout(); box.addLayout(row); edit=QPlainTextEdit(); box.addWidget(edit); path=[None]
        def load():
            p,_=QFileDialog.getOpenFileName(body,'Open text file','','Text (*.txt *.md *.py);;All files (*)')
            if p:
                try:edit.setPlainText(Path(p).read_text(encoding='utf-8')); path[0]=p
                except Exception as e:QMessageBox.warning(body,'Open',str(e))
        def save():
            p=path[0] or QFileDialog.getSaveFileName(body,'Save text file','','Text (*.txt)')[0]
            if p:
                try:Path(p).write_text(edit.toPlainText(),encoding='utf-8'); path[0]=p
                except Exception as e:QMessageBox.warning(body,'Save',str(e))
        button('Open',load,row); button('Save',save,row)
    def files():
        from PySide6.QtWidgets import QFileSystemModel,QTreeView
        body,box,sub=pane('File Explorer'); model=QFileSystemModel(body); model.setRootPath(str(Path.home())); tree=QTreeView(); tree.setModel(model); tree.setRootIndex(model.index(str(Path.home()))); box.addWidget(tree); button('Open in system Explorer',lambda:os.startfile(str(Path.home())) if os.name=='nt' else subprocess.Popen(['xdg-open',str(Path.home())]),box)
    def store():
        body,box,sub=pane('Fusion Store',900,620); box.addWidget(QLabel('Discover apps  •  Windows Package Manager')); search=QLineEdit(); search.setPlaceholderText('Search apps'); box.addWidget(search); scroll=QScrollArea(); scroll.setWidgetResizable(True); content=QWidget(); grid=QGridLayout(content); scroll.setWidget(content); box.addWidget(scroll); output=QPlainTextEdit(); output.setReadOnly(True); output.setMaximumHeight(130); box.addWidget(output); proc=QProcess(body); cards=[]
        def run(action,ident):
            exe=shutil.which('winget') if os.name=='nt' else None
            if not exe:output.setPlainText('WinGet on Windows is required.');return
            if proc.state()!=QProcess.ProcessState.NotRunning:return
            if QMessageBox.question(body,'Confirm',f'{action.title()} {ident} on your Windows computer?')!=QMessageBox.StandardButton.Yes:return
            args=[action,'--id',ident,'--exact','--source','winget']
            if action=='download':
                folder=QFileDialog.getExistingDirectory(body,'Download folder',str(Path.home()/'Downloads'))
                if not folder:return
                args+=['--download-directory',folder]
            output.clear(); proc.start(exe,args)
        proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels); proc.readyReadStandardOutput.connect(lambda:output.appendPlainText(bytes(proc.readAllStandardOutput()).decode('utf-8','replace'))); proc.finished.connect(lambda code,status:output.appendPlainText(f'Exit code: {code}')); proc.errorOccurred.connect(lambda _:output.appendPlainText(proc.errorString()))
        for i,(name,ident) in enumerate([('VLC','VideoLAN.VLC'),('VS Code','Microsoft.VisualStudioCode'),('7-Zip','7zip.7zip'),('LibreOffice','TheDocumentFoundation.LibreOffice'),('Blender','BlenderFoundation.Blender'),('GIMP','GIMP.GIMP.3'),('Audacity','Audacity.Audacity'),('Notepad++','Notepad++.Notepad++')]):
            card=QWidget(); l=QVBoxLayout(card); l.addWidget(QLabel(name)); button('Get',lambda k=ident:run('install',k),l); button('Download installer',lambda k=ident:run('download',k),l); grid.addWidget(card,i//3,i%3); cards.append((name,card))
        search.textChanged.connect(lambda s:[c.setVisible(s.casefold() in n.casefold()) for n,c in cards])
    def personalize():
        body,box,sub=pane('Settings',500,320); box.addWidget(QLabel('Personalization')); combo=QComboBox(); combo.addItems(list(themes)); combo.setCurrentText(prefs['theme']); combo.currentTextChanged.connect(theme); box.addWidget(combo); button('Full screen / windowed',lambda:win.showNormal() if win.isFullScreen() else win.showFullScreen(),box); box.addStretch()
    def taskmanager():
        body,box,sub=pane('Task Manager',500,400); listing=QListWidget(); box.addWidget(listing)
        def refresh():listing.clear(); listing.addItems([s.windowTitle() for s in mdi.subWindowList()])
        button('Refresh',refresh,box); refresh()
    def legacy():subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'--legacy'])
    apps={'Browser':browser,'Files':files,'Store':store,'Notepad':notepad,'Settings':personalize,'Task Manager':taskmanager,'Kali terminal & virtual apps':legacy}
    menu=QMenu(win)
    for name,fn in apps.items():menu.addAction(name,fn)
    menu.addSeparator(); menu.addAction('Exit Fusion',win.close)
    start=QPushButton('Start'); start.setMenu(menu); bar.addWidget(start)
    for name in ('Browser','Files','Store','Notepad','Settings'):button(name,apps[name],bar)
    bar.addStretch(); button('Virtual workspace',legacy,bar)
    def update_tasks():
        while tasks.count():
            item=tasks.takeAt(0)
            if item.widget():item.widget().deleteLater()
        for sub in mdi.subWindowList():button(sub.windowTitle()[:24],lambda s=sub:(s.showNormal(),mdi.setActiveSubWindow(s)),tasks)
    mdi.subWindowActivated.connect(lambda _:update_tasks()); shortcut=QShortcut(QKeySequence('Ctrl+Alt+T'),win); shortcut.activated.connect(legacy)
    win.showMaximized(); return app.exec()

if __name__=='__main__':
    if '--browser' in sys.argv:raise SystemExit(run_browser(sys.argv[2] if len(sys.argv)>2 else 'https://www.wikipedia.org'))
    if '--legacy' in sys.argv:
        root=tk.Tk(); MiniOS(root); root.mainloop()
    else:
        try:raise SystemExit(platinum())
        except ImportError as e:print('Install Qt with: py -m pip install PySide6\n'+str(e)); raise SystemExit(1)
