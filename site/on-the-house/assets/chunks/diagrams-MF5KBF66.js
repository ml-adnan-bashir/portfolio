import{a as g}from"./chunk-35ABFQ5U.js";import"./chunk-NM6J3ND7.js";var u=[{label:"Flowchart",text:`flowchart TD
  A[Choose a tool] --> B[Add your file]
  B --> C{Ready to process?}
  C -->|Yes| D[Create your result]
  C -->|Adjust settings| B
  D --> E[Download and carry on]`},{label:"Sequence",text:`sequenceDiagram
  participant Visitor
  participant Browser
  Visitor->>Browser: Select a local file
  Browser->>Browser: Process on this device
  Browser-->>Visitor: Preview the result
  Visitor->>Browser: Download the result`},{label:"Mind map",text:`mindmap
  root((A useful project))
    Discover
      People
      Goals
    Make
      Prototype
      Refine
    Share
      Test
      Publish`},{label:"Database",text:`erDiagram
  CUSTOMER ||--o{ ORDER : places
  ORDER ||--|{ ORDER_ITEM : contains
  PRODUCT ||--o{ ORDER_ITEM : appears_in
  CUSTOMER {
    int id PK
    string name
  }
  PRODUCT {
    int id PK
    string title
  }`},{label:"Class diagram",text:`classDiagram
  class Document {
    +String title
    +open()
    +export()
  }
  class Page {
    +int number
    +rotate()
  }
  Document "1" *-- "many" Page`},{label:"Gantt chart",text:`gantt
  title A simple project plan
  dateFormat YYYY-MM-DD
  section Discover
  Outline the idea :a, 2026-11-10, 3d
  section Create
  Build the first version :b, after a, 5d
  Review and refine :c, after b, 2d
  section Share
  Publish :milestone, after c, 0d`}],f,w=0,c=e=>{if(e?.aborted)throw new DOMException("Processing cancelled.","AbortError")};function b(e){let t=String(e||"").replace(/\r\n?/g,`
`).trim();if(!t)throw new Error("Enter a diagram definition or load an example.");if(t.length>2e4)throw new Error("Keep the diagram below 20,000 characters. Split a larger diagram into smaller views.");if(t.split(`
`).length>250)throw new Error("Keep the diagram to 250 lines or fewer.");if(/^---(?:\n|$)/.test(t)||/%%\s*\{/.test(t))throw new Error("Configuration directives and front matter are disabled. Enter only the diagram definition.");if(/(?:^|[;\n])\s*(?:click|link)\s/i.test(t))throw new Error("Interactive links and click actions are disabled in this local diagram tool.");if(/(?:https?|ftp|file|data|javascript|vbscript)\s*:|\/\/|@\s*\{|::icon\s*\(/i.test(t))throw new Error("External URLs, image nodes, and icon resources are disabled. Use plain-text labels and standard diagram shapes.");if(/<\/?[a-z][^>]*>|\b(?:href|src)\s*=|url\s*\(|@import|@font-face|javascript\s*:/i.test(t))throw new Error("Use plain-text labels. HTML, external resources, and embedded scripts are disabled.");let l=t.split(`
`).filter(r=>!/^\s*%%/.test(r)).join(`
`).trim(),s=/^(flowchart|graph|sequenceDiagram|classDiagram|erDiagram|gantt|mindmap)\b/.exec(l)?.[1];if(!s)throw new Error("Start with flowchart, sequenceDiagram, classDiagram, erDiagram, gantt, or mindmap.");return{text:t,type:s}}function h(e){return/@import|@font-face|expression\s*\(|behavior\s*:|javascript\s*:|vbscript\s*:|\\/i.test(e)?"":e.replace(/url\s*\(([^)]*)\)/gi,(t,l)=>{let s=l.trim().replace(/^(['"])(.*)\1$/,"$2");return/^#[A-Za-z_][\w:.-]*$/.test(s)?`url(${s})`:"none"})}function v(e){let l=(g.sanitize?g:g(window)).sanitize(e,{USE_PROFILES:{svg:!0,svgFilters:!0},FORBID_TAGS:["script","foreignObject","iframe","image","audio","video","object","embed"],FORBID_ATTR:["onload","onerror"],KEEP_CONTENT:!1}),s=new DOMParser().parseFromString(l,"image/svg+xml"),r=s.documentElement;if(r.localName!=="svg"||s.querySelector("parsererror"))throw new Error("The diagram did not produce a valid SVG image.");for(let a of[r,...r.querySelectorAll("*")]){if(a.localName==="a"){a.replaceWith(...a.childNodes);continue}if(a.localName==="style"){a.textContent=h(a.textContent||"");continue}for(let n of[...a.attributes]){let d=n.localName.toLowerCase();if(d.startsWith("on")){a.removeAttributeNode(n);continue}if(["href","src"].includes(d)&&!/^#[A-Za-z_][\w:.-]*$/.test(n.value.trim())){a.removeAttributeNode(n);continue}if(d==="style"||/url\s*\(/i.test(n.value)){let m=h(n.value);m?a.setAttributeNS(n.namespaceURI,n.name,m):a.removeAttributeNode(n)}}}r.setAttribute("xmlns","http://www.w3.org/2000/svg"),r.removeAttribute("height"),r.setAttribute("width","100%"),r.setAttribute("role","img"),r.setAttribute("aria-label","Diagram created with On the House");let i=(r.getAttribute("viewBox")||"").trim().split(/[\s,]+/).map(Number);if(i.length!==4||i.some(a=>!Number.isFinite(a))||i[2]<=0||i[3]<=0)throw new Error("The diagram has invalid dimensions. Check the definition and try again.");if(i[2]>3e4||i[3]>3e4)throw new Error("The diagram is too large to export comfortably. Divide it into smaller diagrams.");r.setAttribute("style","max-width:100%;height:auto;background:#fffef9;"),r.setAttribute("width",String(Math.ceil(i[2]))),r.setAttribute("height",String(Math.ceil(i[3])));let o=new XMLSerializer().serializeToString(r);if(o.length>5*1024*1024)throw new Error("The generated SVG is larger than 5 MB. Simplify the diagram.");return o}function x(e){if(e?.name==="AbortError")return e;let t=String(e?.str||e?.message||"The diagram could not be rendered.").replace(/<[^>]*>/g,"").trim();return/maximum.*edges|Too many edges|maxEdges/i.test(t)&&(t="This diagram exceeds the 150-connection limit. Divide it into smaller diagrams."),t.length>650&&(t=t.slice(0,650)+"\u2026"),new Error(`Check your diagram definition. ${t}`)}var E=[{id:"diagram-maker",title:"Create a diagram",category:"Diagrams",app:"Diagram Board",description:"Turn a text outline into a flowchart, mind map, sequence, class, database, or Gantt diagram.",tags:["flowchart","mind map","mermaid","uml","er diagram","database diagram","sequence diagram","gantt","timeline"],accept:".mmd,.mermaid,.txt,text/plain",multiple:!1,maxFiles:1,textInput:!0,fields:[],action:"Create diagram",sampleText:u[0].text,samplePresets:u,info:"Write a Mermaid diagram or load a text file. Processing stays in this browser. Export a scalable SVG image. HTML, configuration directives, interactive links, external URLs, and image nodes are disabled. Up to 20,000 characters and 150 connections.",run:async e=>{if(c(e.signal),e.files?.length>1)throw new Error("Choose one diagram text file.");if(e.files?.[0]?.size>8e4)throw new Error("Choose a diagram text file smaller than 80 KB.");let t=e.files?.length?await e.files[0].text():e.text,{text:l,type:s}=b(t);e.setProgress?.(15,"Loading the local diagram engine"),f??=import("./mermaid.core-LOJXJHA3.js").then(o=>o.default);let r=await f;c(e.signal),r.initialize({startOnLoad:!1,securityLevel:"strict",suppressErrorRendering:!0,maxTextSize:2e4,maxEdges:150,secure:["secure","securityLevel","startOnLoad","maxTextSize","maxEdges","suppressErrorRendering","htmlLabels"],htmlLabels:!1,theme:"base",fontFamily:"Arial, sans-serif",themeVariables:{background:"#fffef9",fontFamily:"Arial, sans-serif",fontSize:"14px",primaryColor:"#edf0e8",primaryTextColor:"#18382a",primaryBorderColor:"#718775",lineColor:"#566d5c",secondaryColor:"#e8e1ed",tertiaryColor:"#f4e3d5",clusterBkg:"#f8f6ee",clusterBorder:"#b6c1af",edgeLabelBackground:"#fffef9",titleColor:"#18382a"},flowchart:{htmlLabels:!1,useMaxWidth:!0,curve:"basis",nodeSpacing:36,rankSpacing:46},sequence:{useMaxWidth:!0,actorMargin:55,messageMargin:34},class:{htmlLabels:!1,useMaxWidth:!0},er:{useMaxWidth:!0},gantt:{useMaxWidth:!0},mindmap:{useMaxWidth:!0}});let i=document.createElement("div");i.setAttribute("aria-hidden","true"),i.style.cssText="position:fixed;left:-100000px;top:0;width:1200px;opacity:0;pointer-events:none;",document.body.append(i);try{e.setProgress?.(35,"Laying out your diagram"),await new Promise(p=>requestAnimationFrame(p)),c(e.signal);let o=`oth-diagram-${Date.now().toString(36)}-${++w}`,a=await r.render(o,l,i);c(e.signal),e.setProgress?.(85,"Preparing the vector image");let n=v(a.svg),d=new Blob([n],{type:"image/svg+xml;charset=utf-8"}),m={flowchart:"flowchart",graph:"flowchart",sequenceDiagram:"sequence diagram",classDiagram:"class diagram",erDiagram:"database diagram",gantt:"Gantt chart",mindmap:"mind map"}[s];return{files:[{name:`on-the-house-${m.replace(/ /g,"-")}.svg`,blob:d}],html:n,image:d,summary:`Created a ${m}. Download the SVG to keep it sharp at any size.`,stats:[{label:"Format",value:"SVG vector"},{label:"Diagram",value:m}]}}catch(o){throw c(e.signal),x(o)}finally{i.remove()}}}];export{E as tools};
