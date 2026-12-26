"""Vista de escritorio de Fotos en orden."""
import tkinter as tk
from tkinter import ttk
from pathlib import Path

BG='#f2f5f8'; INK='#172a43'; MUTED='#50657a'; TEAL='#006d62'; MINT='#ddf5ed'; EDGE='#d5e0e8'
WHITE='#ffffff'; FONT='Segoe UI'


def frame(p, color=WHITE, **kw):
    return tk.Frame(p,bg=color,**kw)


def label(p,text,size=14,color=INK,bold=False):
    return tk.Label(p,text=text,bg=p['bg'],fg=color,anchor='w',font=(FONT,-size,'bold' if bold else 'normal'),bd=0)


def button(p,title,action,bg='#e8eef5',fg=INK):
    return tk.Button(p,text=title,command=action,bg=bg,fg=fg,activebackground='#bce7de',activeforeground=INK,disabledforeground='#8996a6',font=(FONT,-14,'bold'),relief='flat',bd=0,padx=16,pady=7,cursor='hand2',highlightthickness=0)


def build(a,modes):
    w=a.w; w.configure(bg=BG); w.minsize(790,600)
    w.geometry(f'{min(980,w.winfo_screenwidth()-48)}x{min(740,w.winfo_screenheight()-90)}')
    style=ttk.Style(w); style.theme_use('clam')
    style.configure('Treeview',font=(FONT,-14),rowheight=30,background=WHITE,fieldbackground=WHITE,foreground=INK,borderwidth=0)
    style.configure('Treeview.Heading',font=(FONT,-13,'bold'),background='#e8eef5',foreground=MUTED,relief='flat',padding=5)
    style.map('Treeview',background=[('selected',MINT)],foreground=[('selected',TEAL)])
    style.configure('Horizontal.TProgressbar',background='#16ac93',troughcolor=EDGE,thickness=4,borderwidth=0)
    head=frame(w,INK,padx=24,pady=12); head.pack(fill='x')
    icon=tk.Canvas(head,width=49,height=43,bg=INK,highlightthickness=0); icon.pack(side='left',padx=(0,12))
    icon.create_polygon(2,4,20,4,25,10,46,10,46,39,2,39,fill='#76d9be')
    icon.create_rectangle(7,13,41,35,fill=WHITE,outline=''); icon.create_oval(28,16,35,23,fill='#efa944',outline='')
    icon.create_polygon(7,35,18,20,26,29,32,25,41,35,fill=TEAL)
    label(head,'Fotos en orden',25,WHITE,True).pack(side='left')
    label(head,'Fotos y videos   /   MOV + MP4',14,'#b9dcd9').pack(side='right')
    foot=frame(w,padx=22,pady=10); foot.pack(side='bottom',fill='x')
    analyze=button(foot,'Analizar archivos',a.analyze,INK,WHITE); analyze.pack(side='left'); a.controls.append(analyze)
    a.cancel=button(foot,'Detener',a.stop.set); a.cancel.pack(side='left',padx=9); a.cancel.config(state='disabled')
    a.move=button(foot,'Mover archivos  →',a.confirm,TEAL,WHITE); a.move.pack(side='right')
    a.bar=ttk.Progressbar(w,mode='indeterminate'); a.bar.pack(side='bottom',fill='x')
    body=frame(w,BG,padx=22,pady=10); body.pack(fill='both',expand=True)
    paths=frame(body,padx=14,pady=6,highlightthickness=1,highlightbackground=EDGE); paths.pack(fill='x')
    for i,title in enumerate(('Origen','Destino')):
        row=frame(paths); row.pack(fill='x',pady=3)
        lab=label(row,title,14,INK,True); lab.config(width=9); lab.pack(side='left')
        var=tk.StringVar(); var.trace_add('write',a.reset); a.paths.append(var)
        b=button(row,'Elegir…',lambda j=i:a.choose(j)); b.pack(side='right',padx=(9,0))
        entry=tk.Entry(row,textvariable=var,font=(FONT,-14),bg='#f7f9fb',fg=INK,bd=0,highlightthickness=1,highlightbackground=EDGE,highlightcolor=TEAL)
        entry.pack(side='left',fill='x',expand=True,ipady=6); a.controls.extend([entry,b])
    same=button(row,'Usar origen',lambda:a.paths[1].set(a.paths[0].get()),MINT,TEAL)
    same.pack(side='right',before=entry,padx=(8,0)); a.controls.append(same)
    dates=frame(body,WHITE,padx=14,pady=6,highlightthickness=1,highlightbackground=EDGE)
    dates.pack(fill='x',pady=(7,0))
    label(dates,'Fecha de captura',14,INK,True).pack(side='left',padx=(0,16))
    a.use_names=tk.BooleanVar(value=False); a.use_names.trace_add('write',a.reset)
    for flag,title in ((False,'Solo metadatos'),(True,'Metadatos + nombre si falta la fecha')):
        opt=tk.Radiobutton(dates,text=title,variable=a.use_names,value=flag,font=(FONT,-14),bg=WHITE,fg=TEAL,selectcolor=MINT,activebackground=MINT,cursor='hand2',highlightthickness=0)
        opt.pack(side='left',padx=6); a.controls.append(opt)
    line=frame(body,BG); line.pack(fill='x',pady=(10,6))
    label(line,'Organización por año',17,INK,True).pack(side='left')
    label(line,'Solo se crean carpetas con archivos',13,MUTED).pack(side='right')
    deck=frame(body,BG); deck.pack(fill='x'); a.cards={}
    for col,(n,title) in enumerate(modes):
        deck.columnconfigure(col,weight=1,uniform='cards')
        card=frame(deck,highlightthickness=2,pady=6,cursor='hand2',takefocus=True)
        card.grid(row=0,column=col,sticky='nsew',padx=(0,7 if col<4 else 0))
        name=label(card,title,14,INK,True); name.pack()
        info=label(card,f'Hasta {12//n} subcarpetas' if n!=12 else 'Sin subcarpetas',13,MUTED); info.pack(pady=2)
        count=label(card,'',13,TEAL,True); count.pack()
        def pick(event,k=n):
            if not a.busy: a.mode.set(k)
        for item in (card,name,info,count): item.bind('<Button-1>',pick)
        card.bind('<space>',pick); card.bind('<Return>',pick)
        a.cards[n]=(card,name,info,count,title)
    a.mode.trace_add('write',lambda *_:render(a))
    a.note=label(body,'',13,MUTED); a.note.pack(fill='x',pady=(5,8))
    line=frame(body,BG); line.pack(fill='x',pady=(0,5))
    label(line,'Vista previa',17,INK,True).pack(side='left')
    a.summary=label(line,'',14,TEAL,True); a.summary.pack(side='right')
    bottom=frame(body,BG); bottom.pack(side='bottom',fill='x',pady=(6,0))
    a.detail=button(bottom,'Ver incidencias',a.issues,'#ffedce','#8b480b')
    a.status=label(bottom,'',13,MUTED); a.status.pack(side='left',fill='x',expand=True)
    box=frame(body,highlightthickness=1,highlightbackground=EDGE); box.pack(fill='both',expand=True)
    tree=a.tree=ttk.Treeview(box,columns=('dir','state','count'),show='headings',height=3)
    for col,title,width,anchor in [('dir','  Carpeta de destino',390,'w'),('state','Estado',150,'center'),('count','Archivos',100,'center')]:
        tree.heading(col,text=title,anchor=anchor); tree.column(col,width=width,stretch=col=='dir',anchor=anchor)
    tree.tag_configure('odd',background='#f5f9fb'); tree.tag_configure('new',foreground=TEAL); tree.tag_configure('placeholder',foreground=MUTED)
    scroll=ttk.Scrollbar(box,command=tree.yview); scroll.pack(side='right',fill='y'); tree.config(yscrollcommand=scroll.set); tree.pack(fill='both',expand=True)


def render(a):
    selected=a.mode.get(); a.tree.delete(*a.tree.get_children())
    for n,(card,name,info,count,title) in a.cards.items():
        active=n==selected; color=MINT if active else WHITE
        card.config(bg=color,highlightbackground=TEAL if active else EDGE,highlightcolor='#ce8328')
        for item in (name,info,count): item.config(bg=color)
        name.config(text=('✓  ' if active else '')+title,fg=TEAL if active else INK)
        text='Cada mes' if n==1 else ('Sin división' if n==12 else f'Cada {n} meses')
        if a.plans:
            total=len(a.plans[n][2]); text=f'{total} nuevas' if total!=1 else '1 nueva'
        count.config(text=text)
    if not a.plans:
        a.summary.config(text=''); a.note.config(text='Analiza para comparar cuántas carpetas nuevas necesita cada opción.')
        a.tree.insert('','end',values=('  Aquí aparecerán las carpetas y sus archivos.','',''),tags=('placeholder',)); return
    mapping,counts,new=a.plans[selected]
    a.moves=a.pending(a.rows,mapping,a.dst)
    a.move.config(state='normal' if a.moves and not a.busy and not a.stop.is_set() else 'disabled')
    a.note.config(text='Las carpetas nuevas incluyen años y Otros. Los archivos ya ubicados no se mueven.')
    a.summary.config(text=f'A mover: {len(a.moves):,}   ·   En su sitio: {len(a.rows)-len(a.moves):,}   ·   Carpetas nuevas: {len(new)}   ·   Sin fecha: {counts[Path("Otros")]}')
    folders=set(counts)|{r.parent for r in counts if len(r.parts)>1}
    for i,r in enumerate(sorted(folders)):
        tags=['odd'] if i%2 else []
        if r in new: tags.append('new')
        a.tree.insert('','end',values=('  '+r.as_posix().replace('/','   /   '),'Nueva' if r in new else 'Existente',counts.get(r,'—')),tags=tags)
