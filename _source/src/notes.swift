// Render the individual instruments offline from Apple's bundled GM bank.
import Foundation
import AVFoundation

let engine = AVAudioEngine()
let sampler = AVAudioUnitSampler()
let fmt = AVAudioFormat(standardFormatWithSampleRate: 48000, channels: 2)!
engine.attach(sampler)
engine.connect(sampler, to: engine.mainMixerNode, format:fmt)
try engine.enableManualRenderingMode(.offline, format: fmt, maximumFrameCount: 4096)
let buf = AVAudioPCMBuffer(pcmFormat:fmt, frameCapacity:4096)!
let bank = URL(fileURLWithPath: "/System/Library/Components/CoreAudio.component/Contents/Resources/gs_instruments.dls")
try engine.start()
func play(_ count:Int,_ data:inout Data) throws {
    for _ in 0..<count {
        _ = try engine.renderOffline(1024, to:buf)
        for i in 0..<Int(buf.frameLength) {
            for c in 0...1 {
                var f = buf.floatChannelData![c][i]
                withUnsafeBytes(of:&f){ data.append(contentsOf:$0) }
            }
        }
    }
}
for (patch,base) in [(45,55),(58,35),(71,67),(70,47),(72,79),(40,67),(61,65),(13,67),(47,35)] {
    try sampler.loadSoundBankInstrument(at:bank,program:UInt8(patch),bankMSB:0x79, bankLSB:0)
    for d in [0,2,3,5,6,7,8,9,10,11,12,14,15] {
        let note = UInt8(base+d)
        var out=Data()
        sampler.startNote(note,withVelocity:106,onChannel:0)
        try play(27,&out)
        sampler.stopNote(note,onChannel:0)
        try play(27,&out)
        try out.write(to:URL(fileURLWithPath:"out/notes/\(patch)_\(Int(note)).raw"))
        var discard=Data()
        try play(14,&discard)
    }
}
engine.stop()
