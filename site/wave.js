// A stack of phase-shifted curves. The drawing is decorative, not a recording.
export function waveform(canvas) {
  const ctx = canvas.getContext("2d")
  let active = false, frame, last = 0
  const reduce = matchMedia("(prefers-reduced-motion: reduce)")
  function draw(time = 0) {
    const {width: w, height: h} = canvas.getBoundingClientRect()
    const scale = Math.min(3, devicePixelRatio)
    if (canvas.width !== Math.round(w * scale) || canvas.height !== Math.round(h * scale)) {
      canvas.width = Math.round(w * scale)
      canvas.height = Math.round(h * scale)
    }
    ctx.setTransform(scale, 0, 0, scale, 0, 0)
    ctx.clearRect(0, 0, w, h)
    const mid = h / 2
    ctx.fillStyle = "#342c222f"
    for (let x=4; x<w; x+=15) {
      for (let y=mid % 15; y<h; y+=15) ctx.fillRect(x,y,1.3,1.3)
    }
    const grad = ctx.createLinearGradient(0,0,w,h*.15)
    grad.addColorStop(0, "#ff9950")
    grad.addColorStop(.33, "#ff521a")
    grad.addColorStop(.64, "#ed4213")
    grad.addColorStop(1, "#ff9555")
    ctx.strokeStyle = grad
    ctx.lineWidth = Math.max(.76, w/520)
    const phase = time / 430
    const n = Math.round(Math.min(w/10,58))
    for (let line=0; line<=n; line++) {
      const t = line/n
      ctx.beginPath()
      for (let px = 0; px <= w; px+=1.3) {
        const x = px/w
        const env = Math.sin(Math.PI*x)**1.65
        const y = Math.sin(14*x + 3.8*t + phase) * (.22+.19*Math.cos(5*x-3*t-1.6))
          + .077 * Math.cos(24*x - t*3 - phase)
          + .065 * Math.sin(8*x+7*t+phase)
        ctx.lineTo(px,mid+h*(env*y + .012*Math.sin(50*x+3*t)))
      }
      ctx.stroke()
    }
  }
  function animate(now) {
    if (now-last>45) {draw(now); last=now}
    frame = requestAnimationFrame(animate)
  }
  new ResizeObserver(() => draw()).observe(canvas)
  return value => {
    if (value === active) return
    active = value
    cancelAnimationFrame(frame)
    if (active && !reduce.matches) frame=requestAnimationFrame(animate)
    else draw()
  }
}
