import cairocffi as C, math, random
W,H=900,1125
def bg(ctx,w,h,c1,c2):
    g=C.RadialGradient(w*.5,h*.38,40,w*.5,h*.45,max(w,h)*.85); g.add_color_stop_rgb(0,*c1); g.add_color_stop_rgb(1,*c2); ctx.set_source(g); ctx.paint()
    # floor
    f=C.LinearGradient(0,h*.72,0,h); f.add_color_stop_rgba(0,0,0,0,0); f.add_color_stop_rgba(1,0,0,0,.10); ctx.set_source(f); ctx.rectangle(0,h*.72,w,h*.28); ctx.fill()
def shadow(ctx,cx,cy,rx,ry,a=.28):
    for i in range(18):
        k=1+i*.06; ctx.save(); ctx.translate(cx,cy); ctx.scale(rx*k,ry*k); ctx.arc(0,0,1,0,2*math.pi); ctx.restore(); ctx.set_source_rgba(0.12,0.08,0.04,a/18); ctx.fill()
def rr(ctx,x,y,w,h,r):
    ctx.new_sub_path(); ctx.arc(x+w-r,y+r,r,-math.pi/2,0); ctx.arc(x+w-r,y+h-r,r,0,math.pi/2); ctx.arc(x+r,y+h-r,r,math.pi/2,math.pi); ctx.arc(x+r,y+r,r,math.pi,1.5*math.pi); ctx.close_path()
def body_grad(ctx,x,w,c,dark=.55,light=1.25):
    g=C.LinearGradient(x,0,x+w,0)
    d=tuple(v*dark for v in c); l=tuple(min(1,v*light) for v in c)
    g.add_color_stop_rgb(0,*d); g.add_color_stop_rgb(.22,*c); g.add_color_stop_rgb(.38,*l); g.add_color_stop_rgb(.55,*c); g.add_color_stop_rgb(1,*d); return g
def gloss(ctx,x,y,w,h,a=.35):
    g=C.LinearGradient(x,0,x+w,0); g.add_color_stop_rgba(0,1,1,1,0); g.add_color_stop_rgba(.5,1,1,1,a); g.add_color_stop_rgba(1,1,1,1,0); ctx.set_source(g); rr(ctx,x,y,w,h,min(w,h)/2); ctx.fill()
def label(ctx,x,y,w,h,bgc,title,sub,tc=(0.15,0.12,0.1)):
    ctx.set_source_rgb(*bgc); rr(ctx,x,y,w,h,10); ctx.fill()
    ctx.select_font_face('DejaVu Serif',C.FONT_SLANT_NORMAL,C.FONT_WEIGHT_NORMAL); ctx.set_source_rgb(*tc)
    fs=min(44,w/ max(6,len(title))*1.6); ctx.set_font_size(fs); e=ctx.text_extents(title); ctx.move_to(x+w/2-e[2]/2-e[0],y+h*.48); ctx.show_text(title)
    ctx.select_font_face('DejaVu Sans',C.FONT_SLANT_NORMAL,C.FONT_WEIGHT_BOLD); ctx.set_font_size(15); e=ctx.text_extents(sub); ctx.set_source_rgba(*tc,.7); ctx.move_to(x+w/2-e[2]/2,y+h*.75); ctx.show_text(sub)
def new(c1,c2,w=W,h=H):
    s=C.ImageSurface(C.FORMAT_RGB24,w,h); ctx=C.Context(s); bg(ctx,w,h,c1,c2); return s,ctx
def jar(ctx,cx,base,w,h,col,lid,t,sub):
    shadow(ctx,cx,base,w*.62,26)
    x=cx-w/2; ctx.set_source(body_grad(ctx,x,w,col)); rr(ctx,x,base-h,w,h,34); ctx.fill()
    ctx.set_source(body_grad(ctx,x-6,w+12,lid,.6,1.35)); rr(ctx,x-6,base-h-70,w+12,86,20); ctx.fill()
    gloss(ctx,x+w*.18,base-h+20,w*.12,h-40,.30); label(ctx,x+w*.12,base-h*.72,w*.76,h*.42,(0.98,0.96,0.92),t,sub)
def bottle(ctx,cx,base,w,h,col,cap,t,sub,neck=.34,lc=(0.98,0.96,0.92),tc=(0.15,0.12,0.1)):
    shadow(ctx,cx,base,w*.6,22); x=cx-w/2
    ctx.set_source(body_grad(ctx,x,w,col)); rr(ctx,x,base-h,w,h,w*.28); ctx.fill()
    nw=w*neck; ctx.set_source(body_grad(ctx,cx-nw/2,nw,col)); ctx.rectangle(cx-nw/2,base-h-60,nw,80); ctx.fill()
    ctx.set_source(body_grad(ctx,cx-nw*.62,nw*1.24,cap,.5,1.4)); rr(ctx,cx-nw*.62,base-h-150,nw*1.24,100,14); ctx.fill()
    gloss(ctx,x+w*.16,base-h+40,w*.1,h-90,.38); label(ctx,x+w*.1,base-h*.62,w*.8,h*.36,lc,t,sub,tc)
def bar(ctx,cx,base,w,h,col,t):
    shadow(ctx,cx,base,w*.58,24); x=cx-w/2
    g=C.LinearGradient(0,base-h,0,base); g.add_color_stop_rgb(0,*[min(1,v*1.25) for v in col]); g.add_color_stop_rgb(1,*[v*.6 for v in col]); ctx.set_source(g); rr(ctx,x,base-h,w,h,40); ctx.fill()
    ctx.select_font_face('DejaVu Serif'); ctx.set_font_size(58); e=ctx.text_extents(t); ctx.set_source_rgba(0,0,0,.28); ctx.move_to(cx-e[2]/2,base-h/2+18); ctx.show_text(t); ctx.set_source_rgba(1,1,1,.18); ctx.move_to(cx-e[2]/2-2,base-h/2+16); ctx.show_text(t)
def perfume(ctx,cx,base,w,h,col,t):
    shadow(ctx,cx,base,w*.6,22); x=cx-w/2
    g=C.LinearGradient(x,base-h,x+w,base); g.add_color_stop_rgba(0,*[min(1,v*1.4) for v in col],.95); g.add_color_stop_rgba(.5,*col,.92); g.add_color_stop_rgba(1,*[v*.5 for v in col],.95); ctx.set_source(g); rr(ctx,x,base-h,w,h,30); ctx.fill()
    ctx.set_source_rgba(1,1,1,.25); rr(ctx,x+18,base-h+18,w-36,h-36,22); ctx.set_line_width(3); ctx.stroke()
    ctx.set_source(body_grad(ctx,cx-55,110,(0.82,0.66,0.38),.55,1.4)); rr(ctx,cx-55,base-h-120,110,110,16); ctx.fill()
    ctx.set_source_rgb(0.55,0.42,0.22); ctx.rectangle(cx-30,base-h-14,60,16); ctx.fill()
    ctx.select_font_face('DejaVu Serif'); ctx.set_font_size(40); e=ctx.text_extents(t); ctx.set_source_rgba(1,1,1,.92); ctx.move_to(cx-e[2]/2,base-h*.42); ctx.show_text(t)
    gloss(ctx,x+w*.14,base-h+30,w*.08,h-60,.45)
def tube(ctx,cx,base,w,h,col,t,sub):
    shadow(ctx,cx,base,w*.62,22); x=cx-w/2
    ctx.set_source(body_grad(ctx,x,w,col)); ctx.move_to(x+10,base-h); ctx.line_to(x+w-10,base-h); ctx.line_to(x+w*.86,base-40); ctx.line_to(x+w*.14,base-40); ctx.close_path(); ctx.fill()
    ctx.set_source(body_grad(ctx,cx-w*.3,w*.6,(0.95,0.93,0.9),.7,1.1)); rr(ctx,cx-w*.3,base-50,w*.6,50,10); ctx.fill()
    ctx.set_source_rgb(*[v*.8 for v in col]); ctx.rectangle(x+4,base-h-14,w-8,20); ctx.fill()
    label(ctx,x+w*.16,base-h*.66,w*.68,h*.34,(0.99,0.97,0.94),t,sub); gloss(ctx,x+w*.18,base-h+20,w*.08,h-80,.3)
def box(ctx,cx,base,w,h,col,t,sub):
    shadow(ctx,cx,base,w*.6,26); x=cx-w/2
    g=C.LinearGradient(x,0,x+w,0); g.add_color_stop_rgb(0,*[v*.7 for v in col]); g.add_color_stop_rgb(.5,*col); g.add_color_stop_rgb(1,*[v*.75 for v in col]); ctx.set_source(g); rr(ctx,x,base-h,w,h,16); ctx.fill()
    ctx.set_source_rgb(0.80,0.64,0.36); ctx.rectangle(cx-14,base-h,28,h); ctx.fill(); ctx.rectangle(x,base-h*.58,w,28); ctx.fill()
    ctx.set_source_rgb(0.86,0.70,0.42)
    for a in (-1,1):
        ctx.save(); ctx.translate(cx,base-h); ctx.scale(a,1); ctx.move_to(0,0); ctx.curve_to(40,-80,120,-60,60,0); ctx.close_path(); ctx.fill(); ctx.restore()
    ctx.select_font_face('DejaVu Serif'); ctx.set_font_size(34); e=ctx.text_extents(t); ctx.set_source_rgba(1,1,1,.92); ctx.move_to(cx-e[2]/2,base-h*.24); ctx.show_text(t)
P=[('karite','Beurre de karité',lambda c: jar(c,450,880,360,300,(0.93,0.86,0.70),(0.55,0.38,0.22),'Karité','PUR · 250 ML'),((0.99,0.96,0.90),(0.90,0.84,0.74))),
   ('coco','Huile de coco vierge',lambda c: bottle(c,450,900,250,520,(0.96,0.95,0.92),(0.40,0.28,0.18),'Coco','VIERGE · 200 ML'),((0.95,0.97,0.96),(0.80,0.86,0.84))),
   ('savon','Savon noir africain',lambda c: bar(c,450,860,460,200,(0.30,0.24,0.20),'AWA'),((0.96,0.93,0.88),(0.84,0.78,0.70))),
   ('lait','Lait corporel cacao',lambda c: bottle(c,450,900,280,470,(0.48,0.30,0.20),(0.92,0.86,0.76),'Cacao','LAIT CORPS · 400 ML',neck=.28),((0.98,0.93,0.88),(0.86,0.76,0.68))),
   ('ambre','Eau de parfum Ambre',lambda c: perfume(c,450,880,300,380,(0.80,0.48,0.20),'Ambre'),((0.99,0.94,0.86),(0.88,0.78,0.64))),
   ('argan','Huile d\'argan',lambda c: bottle(c,450,900,200,400,(0.62,0.40,0.12),(0.12,0.10,0.09),'Argan','100 % PURE · 50 ML',neck=.42),((0.98,0.95,0.90),(0.86,0.80,0.70))),
   ('baume','Crème mains hibiscus',lambda c: tube(c,450,900,250,520,(0.74,0.22,0.30),'Hibiscus','MAINS · 75 ML'),((0.99,0.94,0.94),(0.88,0.78,0.80))),
   ('coffret','Coffret Rituel',lambda c: box(c,450,880,440,380,(0.28,0.33,0.26),'Rituel','COFFRET'),((0.96,0.95,0.90),(0.82,0.83,0.76)))]
for k,n,f,(c1,c2) in P:
    s,ctx=new(c1,c2); f(ctx); s.write_to_png(k+'.png')
# cover : scène
s,ctx=new((0.99,0.95,0.89),(0.78,0.68,0.56),1800,1000)
jar(ctx,560,860,300,250,(0.93,0.86,0.70),(0.55,0.38,0.22),'Karité','PUR · 250 ML')
bottle(ctx,900,880,230,500,(0.96,0.95,0.92),(0.40,0.28,0.18),'Coco','VIERGE · 200 ML')
perfume(ctx,1230,870,260,330,(0.80,0.48,0.20),'Ambre')
s.write_to_png('cover.png')
# logo
s=C.ImageSurface(C.FORMAT_RGB24,400,400); ctx=C.Context(s); ctx.set_source_rgb(0.24,0.29,0.22); ctx.paint(); ctx.select_font_face('DejaVu Serif'); ctx.set_font_size(230); e=ctx.text_extents('A'); ctx.set_source_rgb(0.95,0.88,0.72); ctx.move_to(200-e[2]/2-e[0],200+e[3]/2); ctx.show_text('A'); s.write_to_png('logo.png')
print('ok')
