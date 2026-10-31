'use strict';
// Chat Markdown is rendered from text only. No model-provided HTML, images,
// event handlers or app commands are accepted here.
const ChatMarkdown=(()=>{
 const escape=value=>String(value).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 const safeUrl=value=>{
  const url=value.replace(/\\([\\()])/g,'$1').trim();
  return /^(https?:\/\/|mailto:)[^\s<>\u0000-\u001f\u007f]+$/i.test(url)?url:null;
 };
 const link=(label,url,title='')=>{
  const safe=safeUrl(url);
  return safe?`<a href="${escape(safe)}" target="_blank" rel="noopener noreferrer"${title?` title="${escape(title)}"`:''}>${label}</a>`:label;
 };
 const referenceKey=value=>value.trim().replace(/\s+/g,' ').toLowerCase();
 function inline(text,refs=new Map(),depth=0){
  if(depth>24)return escape(text);
  const tokens=[];
  const literal=value=>tokens.push({html:escape(value)});
  for(let i=0;i<text.length;){
   const rest=text.slice(i),c=text[i];let match;
   if(c==='\\'&&(match=/^\\([!"#$%&'()*+,\-./:;<=>?@[\\\]^_`{|}~])/.exec(rest))){literal(match[1]);i+=match[0].length;continue;}
   if(c==='`'){
    const run=/^`+/.exec(rest)[0],end=text.indexOf(run,i+run.length);
    if(end>=0&&text[end+run.length]!=='`'){
     let code=text.slice(i+run.length,end).replace(/\n/g,' ');
     if(/^ .* $/.test(code)&&/[^ ]/.test(code))code=code.slice(1,-1);
     tokens.push({html:`<code>${escape(code)}</code>`});i=end+run.length;continue;
    }
   }
   if(c==='['||rest.startsWith('![')){
    const image=c==='!',start=i+(image?2:1);let end=start,nesting=1;
    for(;end<text.length;end++){
     if(text[end]==='\\'){end++;continue;}
     if(text[end]==='[')nesting++;if(text[end]===']'&&!--nesting)break;
    }
    if(end<text.length){
     let finish=end+1,destination=null,title='';
     if(text[finish]==='('){
      let close=finish+1,balance=1;
      for(;close<text.length;close++){if(text[close]==='\\'){close++;continue;}if(text[close]==='(')balance++;if(text[close]===')'&&!--balance)break;}
      const target=text.slice(finish+1,close).trim();
      const parsed=/^(?:<([^<>]*)>|([^\s]+?))(?:\s+["'](.*)["'])?$/.exec(target);
      if(close<text.length&&parsed){destination=parsed[1]??parsed[2];title=parsed[3]||'';finish=close+1;}
     }else{
      const ref=/^\[([^\]]*)\]/.exec(text.slice(finish));
      const found=refs.get(referenceKey(ref?.[1]||text.slice(start,end)));
      if(found){destination=found.url;title=found.title;if(ref)finish+=ref[0].length;}
     }
     if(destination!==null){
      // Image syntax is an explicit link, never an automatic remote request.
      const label=inline(text.slice(start,end),refs,depth+1).replace(/<\/?a\b[^>]*>/g,'');
      tokens.push({html:link(label,destination,title)});i=finish;continue;
     }
    }
   }
   if(c==='<'&&(match=/^<(https?:\/\/[^<>\s]+|mailto:[^<>\s]+)>/i.exec(rest))){tokens.push({html:link(escape(match[1]),match[1])});i+=match[0].length;continue;}
   if((i===0||/[\s(]/.test(text[i-1]))&&(match=/^https?:\/\/[^\s<>]+/i.exec(rest))){
    let url=match[0].replace(/[.,!?:;]+$/,'');
    while(url.endsWith(')')&&(url.match(/\)/g)||[]).length>(url.match(/\(/g)||[]).length)url=url.slice(0,-1);
    tokens.push({html:link(escape(url),url)});i+=url.length;continue;
   }
   if(c==='*'||c==='_'||rest.startsWith('~~')){
    const run=new RegExp(`^${c==='*'?'\\*':c}+`).exec(rest)[0],prev=text[i-1]||' ',next=text[i+run.length]||' ';
    const whitespace=v=>/\s/.test(v),punctuation=v=>/[\p{P}\p{S}]/u.test(v);
    const left=!whitespace(next)&&(!punctuation(next)||whitespace(prev)||punctuation(prev));
    const right=!whitespace(prev)&&(!punctuation(prev)||whitespace(next)||punctuation(next));
    tokens.push({char:c,count:run.length,open:left&&(c!=='_'||!right||punctuation(prev)),close:right&&(c!=='_'||!left||punctuation(next))});i+=run.length;continue;
   }
   if(c==='\n'){tokens.push({html:'<br>'});i++;continue;}
   literal(c);i++;
  }
  const html=token=>token.html??escape(token.char.repeat(token.count));
  // Match delimiter runs rather than replacing rendered HTML with regexes, so
  // nested emphasis cannot rewrite code, links, attributes or escaped text.
  for(let close=0;close<tokens.length;close++){
   let end=tokens[close];if(!end.close)continue;
   for(let open=close-1;open>=0;open--){
    const start=tokens[open];if(!start.open||start.char!==end.char)continue;
    if(end.char==='~'&&(start.count<2||end.count<2))continue;
    if(end.char!=='~'&&(start.close||end.open)&&(start.count+end.count)%3===0&&(start.count%3!==0||end.count%3!==0))continue;
    const used=start.count>=2&&end.count>=2?2:1,tag=end.char==='~'?'del':used===2?'strong':'em';
    const inner=tokens.slice(open+1,close).map(html).join('');
    const replacement=[];
    if(start.count>used)replacement.push({...start,count:start.count-used});
    replacement.push({html:`<${tag}>${inner}</${tag}>`});
    if(end.count>used)replacement.push({...end,count:end.count-used});
    tokens.splice(open,close-open+1,...replacement);close=open-1;break;
   }
  }
  return tokens.map(html).join('');
 }
 function render(source){
  const refs=new Map(),lines=String(source??'').replace(/\r\n?/g,'\n').split('\n');
  // Reference definitions are metadata, except inside fenced code blocks.
  let fence=null;
  for(let i=0;i<lines.length;i++){
   const marker=/^ {0,3}(`{3,}|~{3,})/.exec(lines[i]);
   if(marker){if(!fence)fence=marker[1];else if(marker[1][0]===fence[0]&&marker[1].length>=fence.length)fence=null;continue;}
   const ref=!fence&&/^ {0,3}\[([^\]]+)\]:\s*(?:<([^<>]+)>|(\S+))(?:\s+["'](.*)["'])?\s*$/.exec(lines[i]);
   if(ref){refs.set(referenceKey(ref[1]),{url:ref[2]||ref[3],title:ref[4]||''});lines[i]='';}
  }
  const list=line=>/^( {0,3})([-+*]|\d{1,9}[.)])\s+(.*)$/.exec(line);
  const rule=line=>/^ {0,3}(?:(?:\*\s*){3,}|(?:-\s*){3,}|(?:_\s*){3,})$/.test(line);
  const blockStart=line=>/^ {0,3}(?:#{1,6}\s|`{3,}|~{3,}|>)/.test(line)||!!list(line)||rule(line);
  function cells(line){
   const values=[];let current='',code=false;
   for(let i=0;i<line.length;i++){
    if(line[i]==='\\'&&line[i+1]==='|'){current+='|';i++;continue;}
    if(line[i]==='`')code=!code;
    if(line[i]==='|'&&!code){values.push(current.trim());current='';}else current+=line[i];
   }
   values.push(current.trim());if(!values[0])values.shift();if(!values.at(-1))values.pop();return values;
  }
  function blocks(input,depth=0){
   if(depth>24)return `<p>${inline(input.join('\n'),refs)}</p>`;
   const output=[];
   for(let i=0;i<input.length;){
    const line=input[i];let match;
    if(!line.trim()){i++;continue;}
    if((match=/^ {0,3}(`{3,}|~{3,})\s*([^\s]*)?.*$/.exec(line))){
     const code=[],marker=match[1],language=match[2]||'';i++;
     while(i<input.length&&!new RegExp(`^ {0,3}${marker[0]==='`'?'`':'~'}{${marker.length},}\\s*$`).test(input[i]))code.push(input[i++]);
     if(i<input.length)i++;
     output.push(`<pre><code${/^[a-z0-9_+-]+$/i.test(language)?` class="language-${escape(language)}"`:''}>${escape(code.join('\n'))}</code></pre>`);continue;
    }
    if((match=/^ {0,3}(#{1,6})\s+(.*?)(?:\s+#+\s*)?$/.exec(line))){const level=match[1].length;output.push(`<h${level}>${inline(match[2],refs)}</h${level}>`);i++;continue;}
    if(i+1<input.length&&/^ {0,3}(=+|-+)\s*$/.test(input[i+1])){const level=input[i+1].trim()[0]==='='?1:2;output.push(`<h${level}>${inline(line,refs)}</h${level}>`);i+=2;continue;}
    if(rule(line)){output.push('<hr>');i++;continue;}
    if(/^ {0,3}>/.test(line)){
     const quote=[];while(i<input.length&&/^ {0,3}>/.test(input[i]))quote.push(input[i++].replace(/^ {0,3}> ?/,''));
     output.push(`<blockquote>${blocks(quote,depth+1)}</blockquote>`);continue;
    }
    if((match=list(line))){
     const ordered=/\d/.test(match[2]),tag=ordered?'ol':'ul',start=ordered?parseInt(match[2],10):1,items=[];
     while(i<input.length){
      const item=list(input[i]);if(!item||/\d/.test(item[2])!==ordered)break;
      const indent=item[0].length-item[3].length,content=[item[3]];i++;
      while(i<input.length){
       if(!input[i].trim()){
        if(i+1<input.length&&new RegExp(`^ {${indent},}\\S`).test(input[i+1])){content.push('');i++;continue;}break;
       }
       if(new RegExp(`^ {${indent},}`).test(input[i])){content.push(input[i++].slice(indent));continue;}
       if(list(input[i])||blockStart(input[i]))break;
       content.push(input[i++]);
      }
      const task=/^\[([ xX])\]\s+/.exec(content[0]);
      if(task)content[0]=content[0].slice(task[0].length);
      items.push(`<li${task?' class="task-item"':''}>${task?`<input type="checkbox" disabled${task[1]!==' '?' checked':''} aria-label="${task[1]!==' '?'Completed':'Incomplete'}">`:''}${blocks(content,depth+1)}</li>`);
      if(!input[i]?.trim()&&list(input[i+1]||''))i++;
     }
     output.push(`<${tag}${ordered&&start!==1?` start="${start}"`:''}>${items.join('')}</${tag}>`);continue;
    }
    const header=cells(line),separator=i+1<input.length?cells(input[i+1]):[];
    if(line.includes('|')&&separator.length===header.length&&separator.every(cell=>/^:?-{3,}:?$/.test(cell))){
     const align=separator.map(cell=>cell.startsWith(':')&&cell.endsWith(':')?'center':cell.endsWith(':')?'right':'left');
     const row=(values,tag)=>`<tr>${header.map((_,index)=>`<${tag} class="align-${align[index]}">${inline(values[index]||'',refs)}</${tag}>`).join('')}</tr>`;
     i+=2;const rows=[];while(i<input.length&&input[i].trim()&&input[i].includes('|'))rows.push(row(cells(input[i++]),'td'));
     output.push(`<div class="markdown-table" tabindex="0" role="region" aria-label="Table"><table><thead>${row(header,'th')}</thead><tbody>${rows.join('')}</tbody></table></div>`);continue;
    }
    if(/^ {4}\S/.test(line)){
     const code=[];while(i<input.length&&(/^( {4}|\t)/.test(input[i])||!input[i].trim()))code.push(input[i++].replace(/^( {4}|\t)/,''));
     output.push(`<pre><code>${escape(code.join('\n').trimEnd())}</code></pre>`);continue;
    }
    const paragraph=[line];i++;
    while(i<input.length&&input[i].trim()&&!blockStart(input[i])){
     if(i+1<input.length&&/^ {0,3}(=+|-+)\s*$/.test(input[i+1]))break;
     paragraph.push(input[i++]);
    }
    output.push(`<p>${inline(paragraph.join('\n').replace(/ {2,}\n/g,'\n'),refs)}</p>`);
   }
   return output.join('');
  }
  return blocks(lines);
 }
 return {render};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=ChatMarkdown;
