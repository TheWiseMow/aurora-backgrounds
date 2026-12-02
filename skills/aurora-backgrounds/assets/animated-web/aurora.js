/* Aurora WebGL reference renderer. No dependencies. Classic script for file:// demos. */
(() => {
  const palettes = {
    dusk: ['#100d20','#6344d7','#ff246b','#ffe5dc'],
    lagoon: ['#071e23','#176b7b','#47bfa1','#dfefd1'],
    ember: ['#231218','#86454f','#ed794f','#ffe2af']
  };
  const vertex = 'attribute vec2 position; varying vec2 uv; void main(){uv=position*.5+.5;gl_Position=vec4(position,0.,1.);}';
  const fragment = `precision highp float;
    varying vec2 uv;
    uniform float time, seed, amplitude, grain, quiet, offsetX, offsetY, softness;
    uniform vec3 base, support, accent, glow;
    uniform vec2 resolution;
    float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7))+seed)*43758.5453);}
    float ramp(float a,float b,float value){float mid=(a+b)*.5;float halfWidth=(b-a)*.5*softness;return smoothstep(mid-halfWidth,mid+halfWidth,value);}
    void main(){
      vec2 p=vec2(uv.x,1.-uv.y);
      float phase=seed*.127;
      float t=time*.12;
      float x=p.x-offsetX + amplitude*.12*sin(p.y*5.+t+phase);
      float bend=.07*sin(x*5.7+phase)+.045*sin(x*12.3-phase);
      bend+=amplitude*(.09*sin(x*7.+t+phase)+.05*sin(x*13.-t*.63));
      float field=p.y-offsetY+bend+.025*sin(x*23.+p.y*7.+phase);
      vec3 color=mix(base,support,1.-ramp(.30,.70,field));
      color=mix(color,accent,1.-ramp(.20,.46,field));
      color=mix(color,glow,1.-ramp(.02,.30,field));
      float mask=1.-smoothstep(quiet-.12,quiet+.10,p.y);
      color=mix(base,color,mask);
      // Grain is tied to the screen, never to time: no random flashing.
      float n=hash(floor(uv*resolution))-.5;
      color+=n*grain*(.2+.8*mask);
      gl_FragColor=vec4(clamp(color,0.,1.),1.);
    }`;
  const rgb = hex => [1,3,5].map(i=>parseInt(hex.slice(i,i+2),16)/255);
  class Aurora {
    constructor(canvas, options={}) {
      this.canvas=canvas;
      this.options={palette:'dusk',seed:421,speed:1,amplitude:.55,grain:.045,quiet:.43,offsetX:0,offsetY:0,softness:1,...options};
      this.frames=0; this.time=0; this.paused=false; this.inView=true; this.lost=false; this.disposed=false;
      this.media=matchMedia('(prefers-reduced-motion: reduce)');
      this.onVisibility=()=>this.sync();
      this.onPreference=()=>{this.draw();this.sync();};
      this.onLost=e=>{e.preventDefault();this.lost=true;this.canvas.style.opacity='0';this.sync();};
      this.onRestored=()=>{this.lost=false;this.init();this.resize();this.sync();};
      this.canvas.addEventListener('webglcontextlost',this.onLost);
      this.canvas.addEventListener('webglcontextrestored',this.onRestored);
      document.addEventListener('visibilitychange',this.onVisibility);
      this.media.addEventListener('change',this.onPreference);
      this.resizeObserver=new ResizeObserver(()=>this.resize());
      this.resizeObserver.observe(canvas);
      this.intersectionObserver=new IntersectionObserver(entries=>{this.inView=entries[0].isIntersecting;this.sync();});
      this.intersectionObserver.observe(canvas);
      this.set(this.options);
      this.init(); this.resize(); this.sync();
    }
    init(){
      const gl=this.canvas.getContext('webgl',{alpha:false,antialias:false,depth:false,powerPreference:'low-power'});
      this.gl=gl;
      if(!gl){this.canvas.style.opacity='0';return;}
      const shaders=[];
      try {
        const compile=(type,source)=>{
          const shader=gl.createShader(type);shaders.push(shader);gl.shaderSource(shader,source);gl.compileShader(shader);
          if(!gl.getShaderParameter(shader,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(shader));return shader;
        };
        this.program=gl.createProgram();
        gl.attachShader(this.program,compile(gl.VERTEX_SHADER,vertex));
        gl.attachShader(this.program,compile(gl.FRAGMENT_SHADER,fragment));
        gl.linkProgram(this.program);
        if(!gl.getProgramParameter(this.program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(this.program));
        gl.useProgram(this.program);
        this.buffer=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,this.buffer);
        gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,1,-1,-1,1,-1,1,1,-1,1,1]),gl.STATIC_DRAW);
        const loc=gl.getAttribLocation(this.program,'position');gl.enableVertexAttribArray(loc);gl.vertexAttribPointer(loc,2,gl.FLOAT,false,0,0);
        this.uniforms=Object.fromEntries(['time','seed','amplitude','grain','quiet','offsetX','offsetY','softness','base','support','accent','glow','resolution'].map(n=>[n,gl.getUniformLocation(this.program,n)]));
        this.ready=true;this.canvas.style.opacity='1';
      }catch(error){
        this.ready=false;this.error=String(error);this.canvas.style.opacity='0';
        if(this.buffer)gl.deleteBuffer(this.buffer);
        if(this.program)gl.deleteProgram(this.program);
      }finally{shaders.forEach(shader=>gl.deleteShader(shader));}
    }
    set(changes){
      const next={...this.options,...changes};
      Aurora.validate(next);
      this.options=next;
      const [base,support,accent,glow]=next.colors||palettes[next.palette];
      this.canvas.parentElement.style.background=`linear-gradient(to bottom,transparent 15%,${base} 65%),radial-gradient(ellipse at 45% 0%,${glow},${accent} 25%,${support} 48%,${base} 75%)`;
      this.draw();this.sync();
    }
    resize(){
      if(this.disposed)return;
      const rect=this.canvas.getBoundingClientRect();
      // Deliberately cap resolution to limit fragment cost on dense displays.
      const scale=Math.min(devicePixelRatio||1,1.5,1200/Math.max(rect.width,rect.height,1));
      this.canvas.width=Math.max(1,Math.round(rect.width*scale));
      this.canvas.height=Math.max(1,Math.round(rect.height*scale));this.draw();
    }
    draw(){
      if(!this.ready||this.lost||this.disposed)return;
      const gl=this.gl, u=this.uniforms, o=this.options;
      gl.viewport(0,0,this.canvas.width,this.canvas.height);gl.useProgram(this.program);
      gl.uniform1f(u.time,this.time);gl.uniform1f(u.seed,o.seed);gl.uniform1f(u.amplitude,o.amplitude);
      gl.uniform1f(u.grain,o.grain);gl.uniform1f(u.quiet,o.quiet);
      gl.uniform1f(u.offsetX,o.offsetX);gl.uniform1f(u.offsetY,o.offsetY);gl.uniform1f(u.softness,o.softness);
      gl.uniform2f(u.resolution,this.canvas.width,this.canvas.height);
      (o.colors||palettes[o.palette]).forEach((c,i)=>gl.uniform3fv(u[['base','support','accent','glow'][i]],rgb(c)));
      gl.drawArrays(gl.TRIANGLES,0,6);this.frames++;
    }
    shouldRun(){return this.ready&&!this.lost&&!this.disposed&&!this.paused&&!this.media.matches&&!document.hidden&&this.inView&&this.options.speed>0;}
    sync(){
      if(this.raf)cancelAnimationFrame(this.raf);
      this.raf=0;this.last=null;
      if(this.shouldRun())this.raf=requestAnimationFrame(now=>this.tick(now));
      this.canvas.dispatchEvent(new CustomEvent('aurorastate'));
    }
    tick(now){
      this.raf=0;if(!this.shouldRun())return;
      if(this.last===null)this.last=now;
      const elapsed=now-this.last;
      if(elapsed>=1000/30-1){this.time+=Math.min(elapsed,100)/1000*this.options.speed;this.last=now;this.draw();}
      this.raf=requestAnimationFrame(next=>this.tick(next));
    }
    pause(value=true){this.paused=value;this.sync();}
    static validate(next){
      if(!Object.hasOwn(palettes,next.palette))throw Error('Unknown palette');
      if(next.colors!==undefined&&(!Array.isArray(next.colors)||next.colors.length!==4||next.colors.some(c=>typeof c!=='string'||!/^#[0-9a-f]{6}$/i.test(c))))throw Error('colors requires four hex colours');
      for(const [key,min,max] of [['seed',0,65535],['speed',0,6],['amplitude',0,1],['grain',0,.16],['quiet',.3,.8],['offsetX',-.5,.5],['offsetY',-.5,.5],['softness',.5,1.8]]){
        if(!Number.isFinite(next[key])||next[key]<min||next[key]>max)throw Error('Invalid '+key);
      }
      if(!Number.isInteger(next.seed))throw Error('Seed must be an integer');
    }
    recipe(){return JSON.parse(JSON.stringify({renderer:'aurora-webgl-1',...this.options,time:this.time,paused:this.paused}));}
    restore(recipe){
      if(!recipe||typeof recipe!=='object'||Array.isArray(recipe)||recipe.renderer!=='aurora-webgl-1')throw Error('Choose an Aurora web recipe JSON');
      const defaults={palette:'dusk',seed:421,speed:1,amplitude:.55,grain:.045,quiet:.43,offsetX:0,offsetY:0,softness:1};
      const options={};
      for(const key of [...Object.keys(defaults),'colors'])options[key]=recipe[key]??defaults[key];
      Aurora.validate(options);
      const time=recipe.time??0,paused=recipe.paused??false;
      if(!Number.isFinite(time)||time<0||time>1e9||typeof paused!=='boolean')throw Error('Invalid saved animation state');
      // Validate the entire recipe before changing any live state.
      this.options=options;this.time=time;this.paused=paused;this.set({});
    }
    colors(){return [...(this.options.colors||palettes[this.options.palette])];}
    snapshot(){
      if(!this.ready||this.lost||this.disposed)return Promise.reject(Error('PNG export requires an available WebGL canvas'));
      this.draw();return new Promise((resolve,reject)=>this.canvas.toBlob(blob=>blob?resolve(blob):reject(Error('PNG export failed')),'image/png'));
    }
    dispose(){
      if(this.disposed)return;
      this.disposed=true;this.sync();this.resizeObserver.disconnect();this.intersectionObserver.disconnect();
      document.removeEventListener('visibilitychange',this.onVisibility);this.media.removeEventListener('change',this.onPreference);
      this.canvas.removeEventListener('webglcontextlost',this.onLost);this.canvas.removeEventListener('webglcontextrestored',this.onRestored);
      if(this.gl){this.gl.deleteBuffer(this.buffer);this.gl.deleteProgram(this.program);}
      this.canvas.style.opacity='0';
    }
  }
  window.Aurora=Aurora;
})();
