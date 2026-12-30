// In-memory control tests followed by synthetic mixer tests. No speakers,
// microphones, external packs, supplied music, live projects or critic records.
import assert from 'node:assert/strict';

const order = (name, fields={}) => ({do:name, ...fields});
function exercise(api, catalog) {
  const seen = new Set(), used = new Set();
  let id = 'new';
  const state = () => api.piece(id);
  function send(...ops) {
    const did = api.apply(id, ops);
    for (const op of ops) seen.add(op.do);
    id = did.piece;
    return did.made;
  }
  send(order('piece.set',{name:'Test',bpm:120,root:'C',scale:'major'}),
       order('tempo.set',{at:4,bpm:105}),order('metre.set',{at:8,metre:'3/4'}));
  assert(state().tempos.length && state().metres.length);
  send(order('tempo.clear'));
  assert.equal(state().tempos.length,0);
  id = 'new';
  send(order('channel.add',{name:'Trigger',sound:'analog'}),
       order('channel.add',{name:'Bed',sound:'keys'}),
       order('channel.set',{channel:'Bed',under:'Trigger'}),
       order('channel.copy',{channel:'Trigger',name:'Copy'}),
       order('channel.move',{channel:'Copy',to:1}));
  assert.equal(state().channels[0].name,'Copy');
  send(order('channel.remove',{channel:'Copy'}),
       order('pad.set',{channel:'Bed',key:60,name:'Marker',root:60}),
       order('mover.set',{channel:'Trigger',kind:'lfo',to:'cut',much:0.15}),
       order('group.add',{name:'Group',channels:['Bed']}),
       order('group.set',{group:'Group',gain:-2}));
  const [key,bed] = state().channels;
  assert.equal(bed.under,key.id);
  assert.equal(bed.into,state().bunches[0].id);
  assert.equal(state().bunches[0].strip.gain,-2);
  assert.equal(bed.patch.pads[0].key,60);
  assert.equal(key.patch.movers[0].to,'cut');
  send(order('pad.remove',{channel:'Bed',key:60}),order('group.remove',{group:'Group'}),
       order('curve.set',{channel:'Bed',knob:'gain',points:[[0,0],[2,-2],[4,0]]}));
  assert(!state().bunches.length && !state().channels[1].patch.pads.length && state().curves.length === 1);
  send(order('curve.remove',{channel:'Bed',knob:'gain'}));
  assert.equal(state().curves.length,0);

  const payload = {detector:1,over:-18,ratio:1.5,attack:12,release:160,knee:6,mix:100};
  const fx = send(order('fx.add',{channel:'Bed',kind:'compressor',dials:payload}))[0].id;
  const compressor = state().channels[1].strip.fx[0];
  assert.equal(compressor.id,fx);
  assert.equal(compressor.dials.find(x=>x.key==='detector').v,1);
  send(order('fx.set',{id:fx,off:true}));
  assert(state().channels[1].strip.fx[0].off);
  send(order('fx.remove',{id:fx}));
  assert(!state().channels[1].strip.fx.length);
  const pattern = 'Pulse';
  send(order('pattern.add',{name:pattern,text:'C4:1',len:4}),
       order('pattern.write',{pattern,text:'C4:0.5'}),
       order('note.add',{pattern,text:'D4:0.5',at:2}),
       order('note.set',{pattern,pick:{key:'D4'},vel:0.42}),
       order('pattern.set',{pattern,len:4}));
  assert.equal(state().patterns[0].notes[1].vel,0.42);
  send(order('note.remove',{pattern,pick:{key:'D4'}}),
       order('pattern.copy',{pattern,name:'Copy'}),
       order('pattern.merge',{pattern,with:'Copy'}));
  assert.equal(state().patterns[0].notes.length,2);
  send(order('pattern.remove',{pattern:'Copy'}));
  const block = send(order('block.add',{pattern,channel:'Bed',at:0,len:4}))[0].id;
  const copy = send(order('block.copy',{block,at:4}))[0].id;
  send(order('block.set',{block:copy,gain:-3}),order('block.own',{block:copy}));
  assert.notEqual(state().blocks[0].pattern,state().blocks[1].pattern);
  send(order('block.repeat',{block:copy,times:1}));
  assert.equal(state().blocks.length,3);
  send(order('block.remove',{block:state().blocks.find(x=>x.t===8).id}),
       order('block.join',{blocks:[block,copy]}));
  assert.equal(state().blocks.length,1);
  send(order('block.split',{block:state().blocks[0].id,at:2}));
  assert.equal(state().blocks.length,2);
  send(order('part.add',{name:'Unit',at:0,len:4}),
       order('part.set',{part:'Unit',name:'Mark'}),
       order('part.copy',{part:'Mark',name:'End',at:8}));
  assert.equal(state().parts.length,2);
  send(order('part.remove',{part:'End'}),order('span.copy',{from:0,to:2,at:12}),
       order('span.insert',{at:4,len:2}),order('span.remove',{from:4,to:6}));
  assert(state().blocks.some(x=>x.t===12));
  send(order('chord.write',{at:0,text:'C:4'}),
       order('chord.play',{channel:'Trigger',from:0,to:4,name:'Triad'}));
  assert(state().chords.length && state().channels.length === 2);
  send(order('chord.remove',{from:0,to:4}),order('chord.find',{from:0,to:4}));
  assert(state().chords.length);
  const midi = api.answer('music.midi|'+id+'|feel','music.midi');
  assert.equal(Buffer.from(midi,'base64').toString('ascii',0,4),'MThd');
  id = 'new';
  send(order('midi.read',{data:midi,name:'Roundtrip'}));
  assert(state().patterns.some(x=>x.notes.length));
  id = 'new';
  send(order('generate',{style:'house',parts:'drums bass',bars:2,seed:2,follow:false}));
  assert.equal(state().channels.length,2);
  assert(state().blocks.length === 2 && state().patterns.every(x=>x.notes.length));
  const operations = {
    quantise:{grid:0.5},humanise:{seed:4},transpose:{by:2},snap:{scale:'major',root:'C'},
    mirror:{centre:'G4'},invert:{by:1},lead:{low:40,high:65},reverse:{},stretch:{by:1.1},
    legato:{over:0.05},shorten:{by:0.5},strum:{ms:12},arpeggiate:{rate:0.25},chop:{parts:2},
    flam:{ms:12},ramp:{from:0.3,to:0.8},accent:{amount:0.8},euclid:{key:36,hits:3,parts:8},
    ghosts:{key:60,amount:1,seed:5},thin:{amount:0.4},harmonise:{steps:2},groove:{with:'Timing'}
  };
  id='new';
  send(order('pattern.add',{name:'Timing',len:4,text:'C4:1@12 C4:1@-10'}));
  for (const [tool,params] of Object.entries(operations)) {
    send(order('pattern.add',{name:tool,len:4,text:'[C4 E4 G4]:0.3 C#4:0.4 C4:1'}));
    const before=state().patterns.at(-1).notes;
    send(order('note.do',{pattern:tool,tool,...params}));
    const after=state().patterns.at(-1).notes;
    assert(after.length && after.every(n=>Number.isFinite(n.t)&&n.len>0),tool+' invalid notes');
    const musical = notes => notes.map(({id,...note})=>note);
    assert.notDeepEqual(musical(after),musical(before),tool+' did not change the test pattern');
    used.add(tool);
  }
  assert.deepEqual([...seen].sort(),[...catalog.order].sort(),'Order inventory changed');
  assert.deepEqual([...used].sort(),[...catalog.tool].sort(),'Note-tool inventory changed');
  const saved=state();
  api.core.load(api.core.project());
  assert(JSON.stringify(state()) === JSON.stringify(saved),'Note edits did not reopen');
  return {orders:seen.size,noteTools:used.size,compressor};
}


// Deliberately include a transient, hum, two different channels and a short
// bright burst, so a passive or wrongly bypassed insert is detectable.
const rate=48000;
function signals(mixer) {
  const l=new Float32Array(rate), r=new Float32Array(rate), key=new Float32Array(rate);
  for (let i=0;i<rate;i++) {
    const t=i/rate, sine=f=>Math.sin(2*Math.PI*f*t);
    const base=0.25*sine(229)+0.05*sine(50)+(i>16000&&i<21000 ? 0.16*sine(6100):0);
    l[i]=base+0.03*sine(1150); r[i]=base-0.02*sine(1231);
    if(i>=9600 && i<24000) key[i]=0.5*sine(400);
  }
  l[12225]=r[12225]=0.92;
  mixer.asset(20,l,r);
  mixer.asset(21,key,key);
}

function render(mixer,piece) {
  const cue={id:72,kind:'clip',make:'piece',asset:piece.id,len:1};
  mixer.edit({steady:true,bpm:120,reel:{shots:[{id:71,len:1}]},
    sound:{target:0,cues:[cue]},pieces:[piece]});
  mixer.seek(0);
  const [l,r]=mixer.render(rate);
  assert(l.every(Number.isFinite)&&r.every(Number.isFinite),'Nonfinite mixer output');
  return [l,r];
}

function peak(x) {
  let p=0;
  for (const side of x) for (const s of side) p=Math.max(p,Math.abs(s));
  return p;
}

function engines(api,catalog,mixer) {
  const ops=[];
  for (const sound of catalog.sound) {
    ops.push(order('channel.add',{sound,name:sound}));
    if (sound==='sampler'||sound==='grain') {
      ops.push(order('pad.set',{channel:sound,key:60,asset:20,root:60,to:1,lo:48,hi:72}));
    }
    ops.push(order('pattern.add',{channel:sound,name:'Test '+sound,at:0,len:2,
      text:sound==='kit'?'C2:1':'C4:1'}));
  }
  const p=api.piece(api.apply('new',ops).piece);
  assert.equal(p.channels.length,catalog.sound.length);
  const levels={};
  for (const channel of p.channels) {
    const name=channel.name;
    assert.equal(channel.patch.kind,name,'Wrong patch on '+name);
    const blocks=p.blocks.filter(b=>b.channel===channel.id);
    const audio=render(mixer,{...p,channels:[channel],blocks});
    const level=peak(audio);
    assert(level>1e-6,name+' is silent');
    levels[name]=+level.toPrecision(5);
  }
  return levels;
}

function testPage(fx=[], mode='off') {
  const channel={id:40,patch:{kind:'audio'},strip:{fx}};
  const p={id:41,bpm:120,channels:[channel],blocks:[{id:42,t:0,len:2,asset:20,channel:40}]};
  if (mode!=='off') {
    channel.under=44;
    p.channels.push({id:44,patch:{kind:'audio'},mute:mode==='muted',strip:{gain:-60}});
    p.blocks.push({id:43,t:0,len:2,asset:21,channel:44});
  }
  return p;
}
function delta(a,b) {
  let v=0;
  for(let k=0;k<2;k++)for(let i=0;i<a[k].length;i++)v=Math.max(v,Math.abs(a[k][i]-b[k][i]));
  return v;
}

function inserts(api,catalog,mixer) {
  const controls = {
    compressor:{over:-28},multiband:{mid_gain:3},transient:{attack:6},deesser:{over:-45},
    limiter:{top:-16},gate:{over:-6},eq:{b3:5},parametric:{hz:230,gain:3},
    dynamic:{hz:230,over:-40,range:-4},tone:{low:4},filter:{hz:450},reverb:{mix:30},
    convolution:{mix:100,raw:1},spring:{mix:35},delay:{time:0.08,mix:40},width:{wide:60},
    midside:{side:-6},chorus:{mix:35},flanger:{mix:35},phaser:{mix:35},wah:{mix:35},
    tremolo:{deep:40},sweep:{deep:60},distort:{drive:8},amp:{gain:35},cabinet:{box:1},
    overdrive:{drive:40},dirt:{drive:40},fuzz:{drive:50},capture:{gain:3},crush:{bits:6},
    tune:{speed:12,amount:90},robot:{mix:55},formula:{mix:100},clicks:{deep:100},
    hum:{deep:90},centre:{deep:70},invert:{}
  };
  assert.deepEqual(Object.keys(controls).sort(),[...catalog.effect].sort(),'Effect inventory changed');
  const dry=render(mixer,testPage());
  const differences={};
  const piece=api.apply('new',[order('channel.add',{name:'Test',sound:'keys'})]).piece;
  const channel=()=>api.piece(piece).channels[0];
  api.core.send('music|on');
  api.core.send('mu.piece|'+piece);
  for(const [kind,dials] of Object.entries(controls)){
    const id=api.apply(piece,[order('fx.add',{kind,dials,channel:'Test'})]).made[0].id;
    const address='c'+channel().id+'|'+id;
    if(kind==='capture'){
      // A one-cell signal test, no downloaded amp or recording.
      const model={architecture:'LSTM',config:{hidden_size:1,num_layers:1},sample_rate:rate,
        weights:[0,0,0,0,0.8,0,0,0,4,-4,0,4,0,0,1,0]};
      api.core.send('sfx.nam.load|'+address+'|test.nam|'+JSON.stringify(model));
    }
    if(kind==='convolution'){
      const ir=Buffer.alloc(4800*4);
      for(const offset of [0,2,9600,9602])ir.writeInt16LE(offset<4?16000:8000,offset);
      api.core.send('sfx.ir.load|'+address+'|test.wav|'+ir.toString('base64'));
    }
    const effect=channel().strip.fx[0];
    assert.equal(effect?.kind,kind);
    if(kind==='convolution'||kind==='capture')assert(effect.code?.length,kind+' test data missing');
    // The formula editor is separate. Exercise its DSP with a known test expression.
    if(kind==='formula')effect.code='v * 0.5';
    const processed=render(mixer,testPage([effect]));
    const diff=delta(processed,dry);
    assert(diff>1e-6,kind+' did not affect this signal');
    differences[kind]=+diff.toPrecision(5);
    api.apply(piece,[order('fx.set',{id,off:true})]);
    const bypass=render(mixer,testPage(channel().strip.fx));
    assert(delta(bypass,dry)<1e-6,kind+' bypass mismatch');
    api.apply(piece,[order('fx.remove',{id})]);
  }
  return differences;
}

function sidechain(mixer,compressor) {
  // Keep the key playing in both passes. Muting it is a separate negative control.
  const active=render(mixer,testPage([compressor],'on'));
  const bypass=render(mixer,testPage([{...compressor,off:true}],'on'));
  const muted=render(mixer,testPage([compressor],'muted'));
  assert(delta(muted,render(mixer,testPage()))<1e-6,'Muted key still triggers compression');
  function rms(audio,a,b) {
    let sum=0;
    for(const side of audio) for(let i=a;i<b;i++)sum+=side[i]**2;
    return 10*Math.log10(sum/(2*(b-a)));
  }
  const difference=(a,b)=>+(rms(active,a,b)-rms(bypass,a,b)).toFixed(3);
  const before=difference(1200,8400), during=difference(17280,23520), after=difference(44160,47040);
  assert(Math.abs(before)<0.01 && during < -2 && during > -5 && Math.abs(after)<0.5,
    'Unexpected external compressor response '+JSON.stringify({before,during,after}));
  return {before,during,after};
}

export function verify(api,catalog,mixer) {
  const {orders,noteTools,compressor}=exercise(api,catalog);
  signals(mixer);
  const instrumentPeak=engines(api,catalog,mixer);
  const effectDifference=inserts(api,catalog,mixer);
  const sidechainDb=sidechain(mixer,compressor);
  return {status:'ENGINE TESTS PASSED',scope:'Synthetic checks only. No project or listening approval.',
    orders,noteTools,instrumentPeak,effectDifference,sidechainDb};
}

// Read back each key from the actual editor. This validates selection and
// generated data, not the subjective quality or presence of external samples.
export function library(api,catalog) {
  const blank=api.core.project();
  function trial(orders) {
    api.core.load(blank);
    return api.piece(api.apply('new',orders).piece);
  }
  const overlaps=[];
  const count={};
  for(const type of ['preset','kit','tuning']){
    const keys=catalog[type];
    let selected=0;
    for(let i=0;i<keys.length;i+=12){
      const batch=keys.slice(i,i+12);
      const ops=batch.map((key,n)=>order('channel.add',{name:'Test'+n,...(
        type==='tuning'?{sound:'analog',tuning:key}:{sound:key})}));
      const p=trial(ops);
      assert.equal(p.channels.length,batch.length);
      for(const [j,ch] of p.channels.entries()){
        const key=batch[j];
        if(type==='tuning')assert(ch.tuning.length || key==='equal',key+' did not load');
        else if(ch.patch.preset!==key || (type==='kit' && ch.patch.kind!=='kit')){
          const label=catalog.kitConflicts[key];
          assert(type==='kit' && label,'Unexpected selection for '+key);
          const result=trial([order('channel.add',{name:'Full kit',sound:label})]).channels[0].patch;
          assert(result.kind==='kit' && result.preset===key && result.pads.length>1,
              'Kit fallback failed for '+key);
          overlaps.push({key,resolved:ch.patch.kind,useForKit:label,pads:result.pads.length});
        }
        selected++;
      }
    }
    count[type]=selected;
  }
  for(const key of catalog.scale) {
    const p=trial([order('piece.set',{scale:key})]);
    assert.equal(p.scale,key,'Scale mismatch for '+key);
  }
  count.scale=catalog.scale.length;
  let styles=0;
  for(const style of Object.keys(catalog.styleSource)) {
    const p=trial([order('generate',{style,bars:4,seed:2})]);
    assert(p.blocks.length && p.patterns.some(x=>x.notes.length),style+' produced an empty sketch');
    styles++;
  }
  assert(styles>0,'No styles discovered');
  count.styles=styles;
  const ambiguous=[];
  for(const [key,labels] of Object.entries(catalog.presetSearch?.ambiguous || {})) {
    for(const label of labels) {
      const ch=trial([order('channel.add',{name:'Choice',sound:label})]).channels[0];
      assert.equal(ch.patch.preset,key,'Preset label mismatch for '+label);
      ambiguous.push({key,label,engine:ch.patch.kind});
    }
  }
  return {scope:'Parameter, key and pattern checks only. No rendered or listening approval.',
    selected:count,ambiguous,overlaps};
}
