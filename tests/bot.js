(seed)=>{const F=FBD;F.start(false);let s=seed;
 // unpause flag not needed: step() is driven directly
 const S=F.S,D=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y);let held=false,log=[];
 const setAct=(on)=>{ if(on&&!held){pressNow()} held=on; };
 const pressNow=()=>{F.act(0,false);F.act(0,true)};
 const goTo=(p,t)=>{const v=F.via(p,t),dx=v.x-p.x,dy=v.y-p.y,l=Math.hypot(dx,dy)||1;F.stick[0].x=dx/l;F.stick[0].y=dy/l;
   if(p.lx!=null&&Math.hypot(p.x-p.lx,p.y-p.ly)<.6){p.sk=(p.sk||0)+1}else p.sk=Math.max(0,(p.sk||0)-.3);p.lx=p.x;p.ly=p.y;
   if(p.sk>4){const a=F.stick[0].x;F.stick[0].x=-F.stick[0].y;F.stick[0].y=a;if(p.sk>14)p.sk=0}};
 let left=null,cool=0;const T0=F.T;
 for(let n=0;n<14000&&S.mode==='prep';n++){
  const p=S.par[S.act];F.stick[0].x=F.stick[0].y=0;const a=F.prompt(S.act);cool-=1/30;let hold=false;
  const tap=()=>{if(cool<=0){F.act(0,false);F.act(0,true);F.act(0,false);cool=.25}};
  const jobs=[];const cry=S.kids.findIndex(k=>k.cry);
  const pot=S.kids.findIndex(k=>k.potty);
  const goal=()=>{
   if(p.hold&&p.hold.kid!=null){const k=S.kids[p.hold.kid];if(k.potty)return goTo(p,{x:425,y:110});
     if(S.leaving){if(p.x>590&&p.y>635){S.k0=p.hold.kid;tap();F.swap();}else goTo(p,{x:620,y:655});return}
     return tap()}
   if(p.hold){const it=S.items[p.hold.item];
     if(['towels','goggles','bucket','water','hats','float'].includes(it.k)){if(a&&a.tap==='pack')return tap();return goTo(p,{x:500,y:612})}
     let ki=it.k==='suit'?it.kid:S.kids.findIndex(k=>it.k==='cream'?k.suit&&!k.cream:!k.snack&&k.want===it.k);
     if(ki<0||cry>=0||pot>=0)return tap();
     if(a&&a.hold){hold=true;F.act(0,true);return}return goTo(p,S.kids[ki])}
   if(cry>=0){if(a&&a.hold==='hug'){F.act(0,true);hold=true;return}return goTo(p,S.kids[cry])}
   if(pot>=0){if(a&&a.tap==='lift'&&a.kid===pot)return tap();return goTo(p,S.kids[pot])}
   if(S.mess[0]){if(a&&a.hold==='mop'){F.act(0,true);hold=true;return}return goTo(p,S.mess[0])}
   let want=-1;const find=f=>S.items.findIndex(it=>!it.gone&&it.by==null&&f(it));
   if(!S.leaving){for(const k of S.kids)if(want<0&&!k.snack)want=find(it=>it.k===k.want);
    S.kids.forEach((k,i)=>{if(want<0&&!k.suit)want=find(it=>it.k==='suit'&&it.kid===i)});
    if(want<0&&S.kids.some(k=>!k.cream))want=find(it=>it.k==='cream');
    if(want<0)want=find(it=>S.list.includes(it.k));}
   if(want<0||S.t>195){S.leaving=true;const o=S.kids.map((k,i)=>[k,i]).filter(([k])=>!(k.x>532&&k.y>582&&k.wait>0.1)&&k.by==null);if(!o.length)return goTo(p,{x:620,y:655});
      o.sort((x,y)=>D(p,x[0])-D(p,y[0]));const[k,i]=o[0];if(a&&a.tap==='lift'&&a.kid===i)return tap();return goTo(p,k)}
   if(a&&a.tap==='grab'&&a.item===want)return tap();return goTo(p,S.items[want]);
  };goal();if(!hold)F.act(0,false);
  F.step(1/30);
 }
 const r={mode:S.mode,t:Math.round(S.t),min:S.left,prep:S.kids.map(k=>[k.suit,k.cream,k.snack]),packed:S.packed.length,mood:S.kids.map(k=>Math.round(k.mood))};
 F.stick[0].x=F.stick[0].y=0;
 for(let n=0;n<9000&&S.mode==='beach';n++){const p=S.par[S.act];const pr=S.kids.find(k=>k.prob);const a=F.prompt(S.act);F.act(0,false);F.stick[0].x=F.stick[0].y=0;
   if(pr){if(a&&a.hold)F.act(0,true);else goTo(p,pr)}else if(S.stars[0])goTo(p,S.stars[0]);F.step(1/30)}
 r.end=S.mode;r.joy=S.joy;r.fmood=S.kids.map(k=>Math.round(k.mood));r.stars=document.querySelectorAll('.star path[fill="#ffc21a"]').length;return r}
