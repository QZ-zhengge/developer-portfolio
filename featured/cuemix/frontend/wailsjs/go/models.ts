export namespace appdir {
	
	export class Config {
	    version: number;
	    outputDeviceId: string;
	    outputDevice: string;
	    monoPolicy: string;
	    engine: string;
	    sepStrength: number;
	    pythonPath: string;
	    demucsModel: string;
	    customCmd: string;
	    httpEndpoint: string;
	    ffmpegPath: string;
	    sampleRate: number;
	    exportBitDepth: number;
	    masterGain: number;
	    instGain: number;
	    micGain: number;
	    clickGain: number;
	    cueGain: number;
	    vocalMonitorGain: number;
	    enableMic: boolean;
	    enableClick: boolean;
	    enableCue: boolean;
	    enableVocal: boolean;
	    micDirectOnly: boolean;
	    bpm: number;
	    beatsPerBar: number;
	    subdivision: number;
	    accentFirst: boolean;
	    voiceName: string;
	    voiceRate: number;
	    allowMonoSilence: boolean;
	    disableGpu: boolean;
	
	    static createFrom(source: any = {}) {
	        return new Config(source);
	    }
	
	    constructor(source: any = {}) {
	        if ('string' === typeof source) source = JSON.parse(source);
	        this.version = source["version"];
	        this.outputDeviceId = source["outputDeviceId"];
	        this.outputDevice = source["outputDevice"];
	        this.monoPolicy = source["monoPolicy"];
	        this.engine = source["engine"];
	        this.sepStrength = source["sepStrength"];
	        this.pythonPath = source["pythonPath"];
	        this.demucsModel = source["demucsModel"];
	        this.customCmd = source["customCmd"];
	        this.httpEndpoint = source["httpEndpoint"];
	        this.ffmpegPath = source["ffmpegPath"];
	        this.sampleRate = source["sampleRate"];
	        this.exportBitDepth = source["exportBitDepth"];
	        this.masterGain = source["masterGain"];
	        this.instGain = source["instGain"];
	        this.micGain = source["micGain"];
	        this.clickGain = source["clickGain"];
	        this.cueGain = source["cueGain"];
	        this.vocalMonitorGain = source["vocalMonitorGain"];
	        this.enableMic = source["enableMic"];
	        this.enableClick = source["enableClick"];
	        this.enableCue = source["enableCue"];
	        this.enableVocal = source["enableVocal"];
	        this.micDirectOnly = source["micDirectOnly"];
	        this.bpm = source["bpm"];
	        this.beatsPerBar = source["beatsPerBar"];
	        this.subdivision = source["subdivision"];
	        this.accentFirst = source["accentFirst"];
	        this.voiceName = source["voiceName"];
	        this.voiceRate = source["voiceRate"];
	        this.allowMonoSilence = source["allowMonoSilence"];
	        this.disableGpu = source["disableGpu"];
	    }
	}

}

export namespace main {
	
	export class AppInfo {
	    version: string;
	    productName: string;
	    dataDir: string;
	    mediaDir: string;
	    outputDir: string;
	    projectsDir: string;
	    cacheDir: string;
	    configFile: string;
	    fallback: boolean;
	    rootCause: string;
	    exePath: string;
	    platform: string;
	    dirCreated: boolean;
	
	    static createFrom(source: any = {}) {
	        return new AppInfo(source);
	    }
	
	    constructor(source: any = {}) {
	        if ('string' === typeof source) source = JSON.parse(source);
	        this.version = source["version"];
	        this.productName = source["productName"];
	        this.dataDir = source["dataDir"];
	        this.mediaDir = source["mediaDir"];
	        this.outputDir = source["outputDir"];
	        this.projectsDir = source["projectsDir"];
	        this.cacheDir = source["cacheDir"];
	        this.configFile = source["configFile"];
	        this.fallback = source["fallback"];
	        this.rootCause = source["rootCause"];
	        this.exePath = source["exePath"];
	        this.platform = source["platform"];
	        this.dirCreated = source["dirCreated"];
	    }
	}
	export class Capabilities {
	    ffmpegPath: string;
	    ffmpegOk: boolean;
	    ttsOk: boolean;
	    voices: tts.Voice[];
	    backends: separate.Backend[];
	    builtinDecode: string[];
	
	    static createFrom(source: any = {}) {
	        return new Capabilities(source);
	    }
	
	    constructor(source: any = {}) {
	        if ('string' === typeof source) source = JSON.parse(source);
	        this.ffmpegPath = source["ffmpegPath"];
	        this.ffmpegOk = source["ffmpegOk"];
	        this.ttsOk = source["ttsOk"];
	        this.voices = this.convertValues(source["voices"], tts.Voice);
	        this.backends = this.convertValues(source["backends"], separate.Backend);
	        this.builtinDecode = source["builtinDecode"];
	    }
	
		convertValues(a: any, classs: any, asMap: boolean = false): any {
		    if (!a) {
		        return a;
		    }
		    if (a.slice && a.map) {
		        return (a as any[]).map(elem => this.convertValues(elem, classs));
		    } else if ("object" === typeof a) {
		        if (asMap) {
		            for (const key of Object.keys(a)) {
		                a[key] = new classs(a[key]);
		            }
		            return a;
		        }
		        return new classs(a);
		    }
		    return a;
		}
	}
	export class ConvertItem {
	    source: string;
	    name: string;
	    output: string;
	    ok: boolean;
	    message: string;
	
	    static createFrom(source: any = {}) {
	        return new ConvertItem(source);
	    }
	
	    constructor(source: any = {}) {
	        if ('string' === typeof source) source = JSON.parse(source);
	        this.source = source["source"];
	        this.name = source["name"];
	        this.output = source["output"];
	        this.ok = source["ok"];
	        this.message = source["message"];
	    }
	}
	export class CueAudioResult {
	    rel: string;
	    durationSec: number;
	    text: string;
	    error: string;
	
	    static createFrom(source: any = {}) {
	        return new CueAudioResult(source);
	    }
	
	    constructor(source: any = {}) {
	        if ('string' === typeof source) source = JSON.parse(source);
	        this.rel = source["rel"];
	        this.durationSec = source["durationSec"];
	        this.text = source["text"];
	        this.error = source["error"];
	    }
	}
	export class ExportRequest {
	    fileName: string;
	    format: string;
	    durationSec: number;
	    includeInst: boolean;
	    includeVocal: boolean;
	    includeClick: boolean;
	    includeCue: boolean;
	    instGain: number;
	    vocalGain: number;
	    clickGain: number;
	    cueGain: number;
	    metronome: metronome.Spec;
	    cues: project.Cue[];
	    instrumentalRel: string;
	    vocalRel: string;
	    openAfter: boolean;
	
	    static createFrom(source: any = {}) {
	        return new ExportRequest(source);
	    }
	
	    constructor(source: any = {}) {
	        if ('string' === typeof source) source = JSON.parse(source);
	        this.fileName = source["fileName"];
	        this.format = source["format"];
	        this.durationSec = source["durationSec"];
	        this.includeInst = source["includeInst"];
	        this.includeVocal = source["includeVocal"];
	        this.includeClick = source["includeClick"];
	        this.includeCue = source["includeCue"];
	        this.instGain = source["instGain"];
	        this.vocalGain = source["vocalGain"];
	        this.clickGain = source["clickGain"];
	        this.cueGain = source["cueGain"];
	        this.metronome = this.convertValues(source["metronome"], metronome.Spec);
	        this.cues = this.convertValues(source["cues"], project.Cue);
	        this.instrumentalRel = source["instrumentalRel"];
	        this.vocalRel = source["vocalRel"];
	        this.openAfter = source["openAfter"];
	    }
	
		convertValues(a: any, classs: any, asMap: boolean = false): any {
		    if (!a) {
		        return a;
		    }
		    if (a.slice && a.map) {
		        return (a as any[]).map(elem => this.convertValues(elem, classs));
		    } else if ("object" === typeof a) {
		        if (asMap) {
		            for (const key of Object.keys(a)) {
		                a[key] = new classs(a[key]);
		            }
		            return a;
		        }
		        return new classs(a);
		    }
		    return a;
		}
	}
	export class ExportResult {
	    ok: boolean;
	    path: string;
	    paths: string[];
	    message: string;
	    error: string;
	    peak: number;
	
	    static createFrom(source: any = {}) {
	        return new ExportResult(source);
	    }
	
	    constructor(source: any = {}) {
	        if ('string' === typeof source) source = JSON.parse(source);
	        this.ok = source["ok"];
	        this.path = source["path"];
	        this.paths = source["paths"];
	        this.message = source["message"];
	        this.error = source["error"];
	        this.peak = source["peak"];
	    }
	}
	export class Imported {
	    id: string;
	    name: string;
	    sourcePath: string;
	    playbackRel: string;
	    innerFormat: string;
	    wasNCM: boolean;
	    sizeBytes: number;
	    meta: Record<string, string>;
	    coverRel: string;
	    message: string;
	    needFFmpeg: boolean;
	    needsDecode: boolean;
	
	    static createFrom(source: any = {}) {
	        return new Imported(source);
	    }
	
	    constructor(source: any = {}) {
	        if ('string' === typeof source) source = JSON.parse(source);
	        this.id = source["id"];
	        this.name = source["name"];
	        this.sourcePath = source["sourcePath"];
	        this.playbackRel = source["playbackRel"];
	        this.innerFormat = source["innerFormat"];
	        this.wasNCM = source["wasNCM"];
	        this.sizeBytes = source["sizeBytes"];
	        this.meta = source["meta"];
	        this.coverRel = source["coverRel"];
	        this.message = source["message"];
	        this.needFFmpeg = source["needFFmpeg"];
	        this.needsDecode = source["needsDecode"];
	    }
	}
	export class ImportResult {
	    ok: boolean;
	    item?: Imported;
	    error: string;
	    filename: string;
	
	    static createFrom(source: any = {}) {
	        return new ImportResult(source);
	    }
	
	    constructor(source: any = {}) {
	        if ('string' === typeof source) source = JSON.parse(source);
	        this.ok = source["ok"];
	        this.item = this.convertValues(source["item"], Imported);
	        this.error = source["error"];
	        this.filename = source["filename"];
	    }
	
		convertValues(a: any, classs: any, asMap: boolean = false): any {
		    if (!a) {
		        return a;
		    }
		    if (a.slice && a.map) {
		        return (a as any[]).map(elem => this.convertValues(elem, classs));
		    } else if ("object" === typeof a) {
		        if (asMap) {
		            for (const key of Object.keys(a)) {
		                a[key] = new classs(a[key]);
		            }
		            return a;
		        }
		        return new classs(a);
		    }
		    return a;
		}
	}
	
	export class MetronomeResult {
	    rel: string;
	    durationSec: number;
	    bpm: number;
	    beatsPerBar: number;
	    clickCount: number;
	    error: string;
	
	    static createFrom(source: any = {}) {
	        return new MetronomeResult(source);
	    }
	
	    constructor(source: any = {}) {
	        if ('string' === typeof source) source = JSON.parse(source);
	        this.rel = source["rel"];
	        this.durationSec = source["durationSec"];
	        this.bpm = source["bpm"];
	        this.beatsPerBar = source["beatsPerBar"];
	        this.clickCount = source["clickCount"];
	        this.error = source["error"];
	    }
	}
	export class SeparateRequest {
	    backend: string;
	    strength: number;
	    exportWav: boolean;
	
	    static createFrom(source: any = {}) {
	        return new SeparateRequest(source);
	    }
	
	    constructor(source: any = {}) {
	        if ('string' === typeof source) source = JSON.parse(source);
	        this.backend = source["backend"];
	        this.strength = source["strength"];
	        this.exportWav = source["exportWav"];
	    }
	}
	export class SeparationResult {
	    ok: boolean;
	    instrumentalRel: string;
	    vocalRel: string;
	    engine: string;
	    notes: string[];
	    elapsedMs: number;
	    durationSec: number;
	    error: string;
	    instrumentalPath: string;
	    sepVersion: number;
	
	    static createFrom(source: any = {}) {
	        return new SeparationResult(source);
	    }
	
	    constructor(source: any = {}) {
	        if ('string' === typeof source) source = JSON.parse(source);
	        this.ok = source["ok"];
	        this.instrumentalRel = source["instrumentalRel"];
	        this.vocalRel = source["vocalRel"];
	        this.engine = source["engine"];
	        this.notes = source["notes"];
	        this.elapsedMs = source["elapsedMs"];
	        this.durationSec = source["durationSec"];
	        this.error = source["error"];
	        this.instrumentalPath = source["instrumentalPath"];
	        this.sepVersion = source["sepVersion"];
	    }
	}

}

export namespace metronome {
	
	export class Spec {
	    bpm: number;
	    beatsPerBar: number;
	    subdivision: number;
	    accentFirst: boolean;
	    duration: number;
	    sampleRate: number;
	    offsetSec: number;
	    gain: number;
	
	    static createFrom(source: any = {}) {
	        return new Spec(source);
	    }
	
	    constructor(source: any = {}) {
	        if ('string' === typeof source) source = JSON.parse(source);
	        this.bpm = source["bpm"];
	        this.beatsPerBar = source["beatsPerBar"];
	        this.subdivision = source["subdivision"];
	        this.accentFirst = source["accentFirst"];
	        this.duration = source["duration"];
	        this.sampleRate = source["sampleRate"];
	        this.offsetSec = source["offsetSec"];
	        this.gain = source["gain"];
	    }
	}

}

export namespace project {
	
	export class Cue {
	    id: string;
	    timeSec: number;
	    text: string;
	    kind: string;
	    voice: string;
	    rate: number;
	    gain: number;
	    enabled: boolean;
	    audioRel: string;
	
	    static createFrom(source: any = {}) {
	        return new Cue(source);
	    }
	
	    constructor(source: any = {}) {
	        if ('string' === typeof source) source = JSON.parse(source);
	        this.id = source["id"];
	        this.timeSec = source["timeSec"];
	        this.text = source["text"];
	        this.kind = source["kind"];
	        this.voice = source["voice"];
	        this.rate = source["rate"];
	        this.gain = source["gain"];
	        this.enabled = source["enabled"];
	        this.audioRel = source["audioRel"];
	    }
	}
	export class Project {
	    id: string;
	    name: string;
	    createdAt: string;
	    updatedAt: string;
	    sourcePath: string;
	    sourceName: string;
	    wasNCM: boolean;
	    innerFormat: string;
	    sampleRate: number;
	    durationSec: number;
	    instrumentalRel: string;
	    vocalRel: string;
	    playbackRel: string;
	    engine: string;
	    separationAt: string;
	    notes: string[];
	    metronome: metronome.Spec;
	    cues: Cue[];
	
	    static createFrom(source: any = {}) {
	        return new Project(source);
	    }
	
	    constructor(source: any = {}) {
	        if ('string' === typeof source) source = JSON.parse(source);
	        this.id = source["id"];
	        this.name = source["name"];
	        this.createdAt = source["createdAt"];
	        this.updatedAt = source["updatedAt"];
	        this.sourcePath = source["sourcePath"];
	        this.sourceName = source["sourceName"];
	        this.wasNCM = source["wasNCM"];
	        this.innerFormat = source["innerFormat"];
	        this.sampleRate = source["sampleRate"];
	        this.durationSec = source["durationSec"];
	        this.instrumentalRel = source["instrumentalRel"];
	        this.vocalRel = source["vocalRel"];
	        this.playbackRel = source["playbackRel"];
	        this.engine = source["engine"];
	        this.separationAt = source["separationAt"];
	        this.notes = source["notes"];
	        this.metronome = this.convertValues(source["metronome"], metronome.Spec);
	        this.cues = this.convertValues(source["cues"], Cue);
	    }
	
		convertValues(a: any, classs: any, asMap: boolean = false): any {
		    if (!a) {
		        return a;
		    }
		    if (a.slice && a.map) {
		        return (a as any[]).map(elem => this.convertValues(elem, classs));
		    } else if ("object" === typeof a) {
		        if (asMap) {
		            for (const key of Object.keys(a)) {
		                a[key] = new classs(a[key]);
		            }
		            return a;
		        }
		        return new classs(a);
		    }
		    return a;
		}
	}
	export class Summary {
	    id: string;
	    name: string;
	    sourceName: string;
	    durationSec: number;
	    cueCount: number;
	    updatedAt: string;
	    file: string;
	
	    static createFrom(source: any = {}) {
	        return new Summary(source);
	    }
	
	    constructor(source: any = {}) {
	        if ('string' === typeof source) source = JSON.parse(source);
	        this.id = source["id"];
	        this.name = source["name"];
	        this.sourceName = source["sourceName"];
	        this.durationSec = source["durationSec"];
	        this.cueCount = source["cueCount"];
	        this.updatedAt = source["updatedAt"];
	        this.file = source["file"];
	    }
	}

}

export namespace separate {
	
	export class Backend {
	    id: string;
	    name: string;
	    kind: string;
	    available: boolean;
	    detail: string;
	    quality: string;
	    requirement: string;
	
	    static createFrom(source: any = {}) {
	        return new Backend(source);
	    }
	
	    constructor(source: any = {}) {
	        if ('string' === typeof source) source = JSON.parse(source);
	        this.id = source["id"];
	        this.name = source["name"];
	        this.kind = source["kind"];
	        this.available = source["available"];
	        this.detail = source["detail"];
	        this.quality = source["quality"];
	        this.requirement = source["requirement"];
	    }
	}

}

export namespace tts {
	
	export class Voice {
	    name: string;
	    culture: string;
	    gender: string;
	
	    static createFrom(source: any = {}) {
	        return new Voice(source);
	    }
	
	    constructor(source: any = {}) {
	        if ('string' === typeof source) source = JSON.parse(source);
	        this.name = source["name"];
	        this.culture = source["culture"];
	        this.gender = source["gender"];
	    }
	}

}

