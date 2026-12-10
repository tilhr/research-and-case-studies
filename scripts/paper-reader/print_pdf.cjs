// Ask local Chrome to print a single sanitized, self-contained HTML document.
const {spawn} = require('node:child_process');
const fs = require('node:fs');
const [chrome, profile, source, output] = process.argv.slice(2);
const args = ['--headless', '--disable-dev-shm-usage', '--disable-background-networking',
  '--disable-component-update', '--no-first-run', '--remote-debugging-pipe',
  '--user-data-dir='+profile];
if(process.env.PROVENLOOM_LOCAL_CHROME_NO_SANDBOX==='1')args.push('--no-sandbox');
const child=spawn(chrome,args,{stdio:['ignore','ignore','ignore','pipe','pipe']});
const waiting=new Map(); let next=0, buffer='';
const timeout=setTimeout(()=>{child.kill('SIGKILL');process.exitCode=1;},30000);
function send(method,params={},sessionId){
  const id=++next;
  return new Promise((resolve,reject)=>{
    waiting.set(id,{resolve,reject});
    child.stdio[3].write(JSON.stringify({id,method,params,sessionId})+'\0');
  });
}
function abort(error){
  for(const {reject} of waiting.values())reject(error);
  waiting.clear();
}
child.on('exit',()=>abort(new Error('Chrome exited before finishing')));
child.on('error',abort);
child.stdio[4].setEncoding('utf8').on('data',chunk=>{
  buffer+=chunk;
  let end;
  while((end=buffer.indexOf('\0'))!==-1){
    const msg=JSON.parse(buffer.slice(0,end));buffer=buffer.slice(end+1);
    if(!waiting.has(msg.id))continue;
    const {resolve,reject}=waiting.get(msg.id);waiting.delete(msg.id);
    if(msg.error)reject(new Error(msg.error.message));else resolve(msg.result);
  }
});
(async()=>{
  const {targetId}=await send('Target.createTarget',{url:'about:blank'});
  const {sessionId}=await send('Target.attachToTarget',{targetId,flatten:true});
  const call=(method,params)=>send(method,params,sessionId);
  await call('Page.enable');
  const {frameTree}=await call('Page.getFrameTree');
  await call('Page.setDocumentContent',{frameId:frameTree.frame.id,html:fs.readFileSync(source,'utf8')});
  const ready=await call('Runtime.evaluate',{expression:
    'Promise.all([document.fonts.ready,...[...document.images].map(i=>i.decode())]).then(()=>document.readyState)',awaitPromise:true});
  if(ready.exceptionDetails)throw new Error('Printable content did not load');
  const {data}=await call('Page.printToPDF',{preferCSSPageSize:true,generateTaggedPDF:true});
  fs.writeFileSync(output,Buffer.from(data,'base64'));
})().catch(err=>{console.error(err.message);process.exitCode=1})
  .finally(()=>{clearTimeout(timeout);child.kill();});
