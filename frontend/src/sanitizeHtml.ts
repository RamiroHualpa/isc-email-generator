export function sanitizeHtml(html: string): string {
  const document = new DOMParser().parseFromString(html, 'text/html')
  document.querySelectorAll('script, iframe, object, embed, form, meta[http-equiv]').forEach((node) => node.remove())
  document.querySelectorAll('*').forEach((element) => { for (const attribute of [...element.attributes]) { if (attribute.name.toLowerCase().startsWith('on')) element.removeAttribute(attribute.name); if (['href', 'src', 'action'].includes(attribute.name.toLowerCase()) && /^\s*javascript:/i.test(attribute.value)) element.removeAttribute(attribute.name) } })
  return `<!doctype html><html><head><meta charset="utf-8"><style>body{font-family:Arial,sans-serif;padding:28px;color:#1c2635;line-height:1.5;overflow-wrap:anywhere}img{max-width:100%;height:auto}a{pointer-events:none}</style></head><body>${document.body.innerHTML}</body></html>`
}
