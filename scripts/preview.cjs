/* Local preview of the public output at the same /ehemproject/ base as GitHub Pages. */
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '../_site');
const mime = {'.html':'text/html; charset=utf-8','.css':'text/css; charset=utf-8','.js':'application/javascript; charset=utf-8','.json':'application/json','.svg':'image/svg+xml','.jpg':'image/jpeg','.jpeg':'image/jpeg','.png':'image/png','.gif':'image/gif','.webp':'image/webp','.mp4':'video/mp4','.webm':'video/webm','.ogv':'video/ogg','.ico':'image/x-icon','.pdf':'application/pdf','.woff2':'font/woff2','.woff':'font/woff','.ttf':'font/ttf','.xml':'application/xml','.txt':'text/plain; charset=utf-8'};
http.createServer((req,res) => {
  let url;
  try {url = decodeURIComponent(new URL(req.url,'http://localhost').pathname);} catch {res.writeHead(400).end();return;}
  if(url==='/' || url==='/ehemproject'){res.writeHead(302,{Location:'/ehemproject/'}).end();return;}
  if(!url.startsWith('/ehemproject/')){res.writeHead(404).end();return;}
  let file=path.resolve(root,'.'+url.slice('/ehemproject'.length));
  if(!file.startsWith(root+path.sep) && file!==root){res.writeHead(403).end();return;}
  if(fs.existsSync(file) && fs.statSync(file).isDirectory()){
    if(!url.endsWith('/')){res.writeHead(301,{Location:url+'/'}).end();return;}
    file=path.join(file,'index.html');
  }
  let status=200;
  if(!fs.existsSync(file) || !fs.statSync(file).isFile()){file=path.join(root,'404.html');status=404;}
  if(!fs.existsSync(file)){res.writeHead(404).end();return;}
  const size=fs.statSync(file).size;
  const headers={'Content-Type':mime[path.extname(file)] || 'application/octet-stream','Accept-Ranges':'bytes'};
  const match=req.headers.range?.match(/^bytes=(\d+)-(\d*)$/);
  if(match && status===200){
    const start=+match[1],end=Math.min(match[2]?+match[2]:size-1,size-1);
    if(start>end){res.writeHead(416,{'Content-Range':`bytes */${size}`}).end();return;}
    res.writeHead(206,{...headers,'Content-Range':`bytes ${start}-${end}/${size}`,'Content-Length':end-start+1});
    fs.createReadStream(file,{start,end}).pipe(res);
  }else{res.writeHead(status,{...headers,'Content-Length':size});fs.createReadStream(file).pipe(res);}
}).listen(4173,'127.0.0.1',()=>console.log('Preview: http://127.0.0.1:4173/ehemproject/'));
