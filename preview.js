// Only a command template is edited. No repository data is read in the browser.
const zh=document.documentElement.lang==='zh-CN'
const terminals=[...document.querySelectorAll('.terminal')]
const palette=document.getElementById('theme')
const card=document.querySelector('.share img')
const example=document.querySelector('.share a.example')
const render=()=>{
  card.src=card.dataset[palette.value]
  palette.parentElement.dataset.theme=palette.value
  example.href=card.src
  example.download=(palette.value==='classic'?'week':'storybook')+(zh?'.zh-CN.svg':'.svg')
  for(const panel of terminals){
    const code=panel.querySelector('code')
    const source=panel.querySelector('select').value
    const template=code.dataset[source]
    const command=palette.value==='classic'?template.replace(' --theme storybook',''):template
    // Wrap between arguments, keeping flags like --theme on one line.
    code.replaceChildren()
    for(const word of command.split(' ')){
      const part=document.createElement('span')
      if(word.startsWith('--'))part.className='flag'
      part.textContent=word
      if(code.childNodes.length)code.append(' ')
      code.append(part)
    }
    panel.querySelector('.hint').hidden=source!=='local'
    panel.querySelector('button span').textContent=zh?'复制':'Copy'
  }
}
palette.parentElement.hidden=false
palette.onchange=render
for(const panel of terminals){
  const code=panel.querySelector('code')
  code.dataset.demo=code.textContent
  const button=panel.querySelector('button')
  const label=button.querySelector('span')
  const hint=document.createElement('small')
  hint.className='hint'
  hint.textContent=zh?'预览使用虚构数据。请在脚本所在目录运行命令。':'Run this in the script folder. The preview uses demo data.'
  panel.append(hint)
  let reset
  button.hidden=false
  panel.querySelector('select').onchange=event=>{
    // Keep the same data source when switching between output tabs.
    for(const block of terminals){
      block.querySelector('select').value=event.target.value
    }
    render()
  }
  button.onclick=async()=>{
    const text=code.textContent
    clearTimeout(reset)
    try{
      await navigator.clipboard.writeText(text)
      if(code.textContent!==text)return
      label.textContent=zh?'已复制':'Copied'
    }catch{
      if(code.textContent!==text)return
      const range=document.createRange()
      range.selectNodeContents(code)
      const selection=window.getSelection()
      selection.removeAllRanges()
      selection.addRange(range)
      label.textContent=zh?'请手动复制':'Copy manually'
    }
    reset=setTimeout(()=>{label.textContent=zh?'复制':'Copy'},2600)
  }
  label.setAttribute('aria-live','polite')
}
render()

// Keep the basic preview, downloads and radio tabs working without dialog support.
const viewer=document.querySelector('dialog')
if(typeof viewer?.showModal==='function'){
  const viewport=viewer.querySelector('.viewport')
  const zoom=viewer.querySelector('#enlarge')
  const resize=large=>{
    viewport.classList.toggle('large',large)
    zoom.setAttribute('aria-pressed',String(large))
    viewport.scrollTo(0,0)
  }
  for(const button of document.querySelectorAll('.zoom')){
    button.hidden=false
    button.onclick=()=>{
      const panel=button.closest('.output')
      const copy=panel.querySelector('.paper').cloneNode(true)
      copy.removeAttribute('tabindex')
      viewport.replaceChildren(copy)
      viewer.querySelector('h2').textContent=panel.querySelector('h2').textContent
      viewer.showModal()
      resize(false)
    }
  }
  zoom.onclick=()=>resize(!viewport.classList.contains('large'))
  viewer.querySelector('#close').onclick=()=>viewer.close()
  viewer.onclose=()=>viewport.replaceChildren()
  viewer.onclick=event=>{
    if(event.target!==viewer)return
    const r=viewer.getBoundingClientRect()
    if(event.clientX<r.left||event.clientX>r.right||event.clientY<r.top||event.clientY>r.bottom)viewer.close()
  }
}
