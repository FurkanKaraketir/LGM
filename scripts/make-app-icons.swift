// Renders the LGM app icons from one vector drawing of the logo.
// macOS: squircle on the macOS icon grid (1024 canvas, 824 body, drop shadow) -> app_logo.icns.
// Windows/Linux: the same artwork in a full square with a frame -> app_logo.ico / app_logo.png.
// Usage: swift scripts/make-app-icons.swift <out.iconset> <square-png-dir>
//        iconutil -c icns <out.iconset> -o src/assets/app_logo.icns
//        python3 scripts/make-ico.py <square-png-dir> src/assets/app_logo.ico
//        cp <square-png-dir>/256.png src/assets/app_logo.png
import CoreGraphics
import Foundation
import ImageIO
import UniformTypeIdentifiers

// Logo geometry in the original 256 px artwork, mapped into 80% of the body (centred) so the
// nodes clear the rounded corners.
func map(_ x: CGFloat, _ y: CGFloat, into body: CGRect) -> CGPoint {
    let scale = body.width * 0.8 / 248
    return CGPoint(x: body.minX + body.width * 0.1 + (x - 4) * scale,
                   y: body.minY + body.width * 0.1 + (y - 4) * scale)
}

func cubic(_ p0: CGPoint, _ p1: CGPoint, _ p2: CGPoint, _ p3: CGPoint, _ t: CGFloat) -> (CGPoint, CGPoint) {
    let u = 1 - t
    let point = CGPoint(
        x: u * u * u * p0.x + 3 * u * u * t * p1.x + 3 * u * t * t * p2.x + t * t * t * p3.x,
        y: u * u * u * p0.y + 3 * u * u * t * p1.y + 3 * u * t * t * p2.y + t * t * t * p3.y)
    let tangent = CGPoint(
        x: 3 * u * u * (p1.x - p0.x) + 6 * u * t * (p2.x - p1.x) + 3 * t * t * (p3.x - p2.x),
        y: 3 * u * u * (p1.y - p0.y) + 6 * u * t * (p2.y - p1.y) + 3 * t * t * (p3.y - p2.y))
    return (point, tangent)
}

// Superellipse (n = 5) approximates the continuous-corner macOS icon shape better than circular arcs.
func squircle(in rect: CGRect) -> CGPath {
    let path = CGMutablePath()
    let n: CGFloat = 5
    let a = rect.width / 2, b = rect.height / 2
    let steps = 720
    for i in 0...steps {
        let theta = CGFloat(i) / CGFloat(steps) * 2 * .pi
        let c = cos(theta), s = sin(theta)
        let x = rect.midX + a * (c < 0 ? -1 : 1) * pow(abs(c), 2 / n)
        let y = rect.midY + b * (s < 0 ? -1 : 1) * pow(abs(s), 2 / n)
        i == 0 ? path.move(to: CGPoint(x: x, y: y)) : path.addLine(to: CGPoint(x: x, y: y))
    }
    path.closeSubpath()
    return path
}

func render(size: Int, square: Bool) -> CGImage {
    let space = CGColorSpace(name: CGColorSpace.sRGB)!
    let ctx = CGContext(data: nil, width: size, height: size, bitsPerComponent: 8, bytesPerRow: 0,
                        space: space, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
    let k = CGFloat(size) / 1024
    ctx.scaleBy(x: k, y: -k)  // flip so the drawing uses top-left coordinates like the artwork
    ctx.translateBy(x: 0, y: -1024)

    let bodyRect = square ? CGRect(x: 0, y: 0, width: 1024, height: 1024)
                          : CGRect(x: 100, y: 100, width: 824, height: 824)
    let body = square ? CGPath(rect: bodyRect, transform: nil) : squircle(in: bodyRect)
    let u = bodyRect.width / 824  // stroke widths and sizes are tuned for the 824 px macOS body
    func at(_ x: CGFloat, _ y: CGFloat) -> CGPoint { map(x, y, into: bodyRect) }
    ctx.saveGState()
    // Shadow offset and blur are in device space: scale them with the icon size
    if !square {
        ctx.setShadow(offset: CGSize(width: 0, height: -12 * k), blur: 28 * k,
                      color: CGColor(srgbRed: 0, green: 0, blue: 0, alpha: 0.3))
    }
    ctx.addPath(body)
    ctx.setFillColor(CGColor(srgbRed: 1, green: 1, blue: 1, alpha: 1))
    ctx.fillPath()
    ctx.restoreGState()

    ctx.saveGState()
    ctx.addPath(body)
    ctx.clip()
    let gradient = CGGradient(colorsSpace: space,
                              colors: [CGColor(srgbRed: 1, green: 1, blue: 1, alpha: 1),
                                       CGColor(srgbRed: 0.93, green: 0.93, blue: 0.95, alpha: 1)] as CFArray,
                              locations: [0, 1])!
    ctx.drawLinearGradient(gradient, start: CGPoint(x: 512, y: bodyRect.minY),
                           end: CGPoint(x: 512, y: bodyRect.maxY), options: [])

    let ink = CGColor(srgbRed: 0.11, green: 0.11, blue: 0.12, alpha: 1)
    let line: CGFloat = 22 * u
    if square {  // the square icons keep the original frame
        ctx.setStrokeColor(ink)
        ctx.setLineWidth(line)
        ctx.stroke(bodyRect.insetBy(dx: line / 2, dy: line / 2))
    }
    let nodeA = at(44, 40), nodeB = at(210, 216)
    let radius: CGFloat = 40 * u
    let p0 = at(46, 52), p1 = at(48, 112), p2 = at(96, 176), p3 = at(199, 211)

    ctx.setStrokeColor(ink)
    ctx.setLineWidth(line)
    ctx.setLineCap(.round)
    ctx.move(to: p0)
    ctx.addCurve(to: p3, control1: p1, control2: p2)
    ctx.strokePath()

    let (tip, tangent) = cubic(p0, p1, p2, p3, 0.42)
    let length = hypot(tangent.x, tangent.y)
    let d = CGPoint(x: tangent.x / length, y: tangent.y / length)
    let nrm = CGPoint(x: -d.y, y: d.x)
    let head: CGFloat = 86 * u, half: CGFloat = 40 * u
    let point = CGPoint(x: tip.x + d.x * head / 2, y: tip.y + d.y * head / 2)
    let back = CGPoint(x: tip.x - d.x * head / 2, y: tip.y - d.y * head / 2)
    ctx.setFillColor(ink)
    ctx.move(to: point)
    ctx.addLine(to: CGPoint(x: back.x + nrm.x * half, y: back.y + nrm.y * half))
    ctx.addLine(to: CGPoint(x: back.x - nrm.x * half, y: back.y - nrm.y * half))
    ctx.closePath()
    ctx.fillPath()

    for center in [nodeA, nodeB] {
        let circle = CGRect(x: center.x - radius, y: center.y - radius, width: 2 * radius, height: 2 * radius)
        ctx.setFillColor(CGColor(srgbRed: 1, green: 1, blue: 1, alpha: 1))
        ctx.fillEllipse(in: circle)
        ctx.strokeEllipse(in: circle)
    }
    ctx.restoreGState()
    return ctx.makeImage()!
}

func write(_ image: CGImage, to url: URL) {
    let dest = CGImageDestinationCreateWithURL(url as CFURL, UTType.png.identifier as CFString, 1, nil)!
    CGImageDestinationAddImage(dest, image, nil)
    precondition(CGImageDestinationFinalize(dest), "could not write \(url.path)")
}

let iconset = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
let squareDir = URL(fileURLWithPath: CommandLine.arguments[2], isDirectory: true)
for dir in [iconset, squareDir] {
    try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
}
for base in [16, 32, 128, 256, 512] {
    for scale in [1, 2] {
        let name = scale == 1 ? "icon_\(base)x\(base).png" : "icon_\(base)x\(base)@2x.png"
        write(render(size: base * scale, square: false), to: iconset.appendingPathComponent(name))
    }
}
for size in [16, 24, 32, 48, 64, 128, 256] {
    write(render(size: size, square: true), to: squareDir.appendingPathComponent("\(size).png"))
}
