const fs=require('fs'); const path=require('path'); const {WASI}=require('wasi');
const mod=process.argv[2]; const cwd=process.cwd(); const tc=path.dirname(path.resolve(mod));
const wasi=new WASI({version:'preview1',args:[path.basename(mod),...process.argv.slice(3)],env:{bB:tc,PWD:cwd},preopens:{'.':cwd,[cwd]:cwd,[tc]:tc},returnOnExit:true});
WebAssembly.instantiate(fs.readFileSync(mod),wasi.getImportObject()).then(({instance})=>process.exitCode=wasi.start(instance)).catch(e=>{console.error(e);process.exitCode=1});
