import React, { useState, useRef, useEffect } from 'react';
import { 
  Camera, 
  Upload, 
  Leaf, 
  AlertCircle, 
  CheckCircle2, 
  RefreshCcw, 
  Droplets, 
  ShieldCheck, 
  Activity,
  X
} from 'lucide-react';

const apiKey = ""; 

export default function App() {
  const [mode, setMode] = useState('upload'); 
  const [image, setImage] = useState(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [isCameraActive, setIsCameraActive] = useState(false);
  
  const fileInputRef = useRef(null);
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const streamRef = useRef(null);

  // Stop camera on unmount
  useEffect(() => {
    return () => stopCamera();
  }, []);

  // Effect to handle video playback once the video element and stream are ready
  useEffect(() => {
    if (isCameraActive && videoRef.current && streamRef.current) {
      videoRef.current.srcObject = streamRef.current;
      videoRef.current.play().catch(err => {
        console.error("Video play failed:", err);
        setError("Camera preview failed to start. Please try again.");
      });
    }
  }, [isCameraActive]);

  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach(track => track.stop());
      streamRef.current = null;
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
    setIsCameraActive(false);
  };

  const startCamera = async () => {
    setError(null);
    setResult(null);
    stopCamera();

    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setError("Camera API not supported. Try opening in a new tab or using HTTPS.");
      return;
    }

    // Try standard constraints first, then fallback to basic video
    const attempts = [
      { video: { facingMode: { ideal: "environment" } } },
      { video: true }
    ];

    for (const constraints of attempts) {
      try {
        const stream = await navigator.mediaDevices.getUserMedia(constraints);
        streamRef.current = stream;
        setIsCameraActive(true);
        setMode('camera');
        return; 
      } catch (err) {
        console.warn("Attempt failed with constraints:", constraints, err);
        continue;
      }
    }

    setError("Unable to access camera. Please check permissions or use the upload option.");
  };

  const captureFrame = () => {
    if (videoRef.current && canvasRef.current && isCameraActive) {
      const video = videoRef.current;
      const canvas = canvasRef.current;
      
      canvas.width = video.videoWidth || 640;
      canvas.height = video.videoHeight || 480;
      
      const ctx = canvas.getContext('2d');
      ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
      
      const dataUrl = canvas.toDataURL('image/png');
      setImage(dataUrl);
      analyzeCrop(dataUrl.split(',')[1]);
      stopCamera();
    }
  };

  const handleFileUpload = (e) => {
    const file = e.target.files[0];
    if (file) {
      const reader = new FileReader();
      reader.onloadend = () => {
        setImage(reader.result);
        analyzeCrop(reader.result.split(',')[1]);
      };
      reader.readAsDataURL(file);
    }
  };

  const analyzeCrop = async (base64) => {
    setLoading(true);
    setError(null);
    setResult(null);

    const prompt = `Act as an expert plant pathologist. Analyze this leaf image and provide a detailed diagnostic report in JSON format with the following keys:
    "disease_name": string,
    "confidence": string (percentage),
    "status": "Healthy" | "Diseased",
    "severity": "Low" | "Moderate" | "High",
    "symptoms": array of strings,
    "cause": string,
    "treatment": array of strings,
    "prevention": array of strings.
    If the image is not a leaf, return {"error": "Please provide a clear image of a plant leaf."}`;

    try {
      const response = await fetch(
        `https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-09-2025:generateContent?key=${apiKey}`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            contents: [{
              parts: [{ text: prompt }, { inlineData: { mimeType: "image/png", data: base64 } }]
            }],
            generationConfig: { responseMimeType: "application/json" }
          })
        }
      );

      if (!response.ok) throw new Error("API call failed");

      const data = await response.json();
      const textResponse = data.candidates?.[0]?.content?.parts?.[0]?.text;
      const parsed = JSON.parse(textResponse);
      
      if (parsed.error) setError(parsed.error);
      else setResult(parsed);
    } catch (err) {
      setError("AI analysis failed. Please try again with a clearer photo.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-neutral-50 p-4 md:p-8 font-sans">
      <div className="max-w-4xl mx-auto">
        <header className="flex items-center gap-4 mb-8">
          <div className="bg-emerald-600 p-3 rounded-2xl text-white shadow-lg shadow-emerald-200">
            <Leaf size={28} />
          </div>
          <div>
            <h1 className="text-2xl font-black text-neutral-800 tracking-tight">AgroVision <span className="text-emerald-600">Pro</span></h1>
            <p className="text-neutral-500 text-xs font-bold uppercase tracking-widest">Real-Time ML Diagnosis</p>
          </div>
        </header>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          <div className="space-y-6">
            <div className="bg-white rounded-3xl p-6 shadow-xl shadow-neutral-200/50 border border-neutral-100">
              <div className="flex gap-2 mb-6">
                <button 
                  onClick={() => { setMode('upload'); stopCamera(); }}
                  className={`flex-1 py-3 rounded-xl text-sm font-bold flex items-center justify-center gap-2 transition-all ${mode === 'upload' ? 'bg-emerald-600 text-white' : 'bg-neutral-100 text-neutral-500'}`}
                >
                  <Upload size={18} /> Upload
                </button>
                <button 
                  onClick={startCamera}
                  className={`flex-1 py-3 rounded-xl text-sm font-bold flex items-center justify-center gap-2 transition-all ${mode === 'camera' ? 'bg-emerald-600 text-white' : 'bg-neutral-100 text-neutral-500'}`}
                >
                  <Camera size={18} /> {isCameraActive ? 'Camera Active' : 'Start Camera'}
                </button>
              </div>

              <div className="relative aspect-square md:aspect-[4/3] bg-neutral-900 rounded-2xl overflow-hidden shadow-inner">
                {mode === 'camera' && isCameraActive ? (
                  <>
                    <video 
                      ref={videoRef} 
                      autoPlay 
                      playsInline 
                      muted
                      className="w-full h-full object-cover" 
                    />
                    <div className="absolute inset-0 border-2 border-emerald-400/30 pointer-events-none flex items-center justify-center">
                       <div className="w-48 h-48 border-2 border-dashed border-emerald-400/50 rounded-full animate-pulse" />
                    </div>
                    <button 
                      onClick={captureFrame}
                      className="absolute bottom-6 left-1/2 -translate-x-1/2 w-16 h-16 bg-white rounded-full border-4 border-emerald-600/20 flex items-center justify-center active:scale-90 transition-transform shadow-2xl"
                    >
                      <div className="w-12 h-12 bg-emerald-600 rounded-full" />
                    </button>
                    <button 
                      onClick={stopCamera}
                      className="absolute top-4 right-4 p-2 bg-black/50 text-white rounded-full hover:bg-black/70"
                    >
                      <X size={20} />
                    </button>
                  </>
                ) : image ? (
                  <div className="relative w-full h-full">
                    <img src={image} className="w-full h-full object-contain" alt="Captured leaf" />
                    <button 
                      onClick={() => { setImage(null); setResult(null); }}
                      className="absolute top-4 right-4 p-2 bg-black/50 text-white rounded-full hover:bg-black/70"
                    >
                      <RefreshCcw size={18} />
                    </button>
                  </div>
                ) : (
                  <div className="flex flex-col items-center justify-center h-full text-neutral-500 gap-3 p-6 text-center">
                    <Activity className="opacity-20" size={48} />
                    <p className="text-sm font-medium">Capture or upload a leaf photo</p>
                    <button 
                      onClick={() => fileInputRef.current.click()}
                      className="mt-4 px-4 py-2 bg-neutral-200 text-neutral-700 rounded-lg text-xs font-bold hover:bg-neutral-300 transition-colors"
                    >
                      Browse Files
                    </button>
                  </div>
                )}
                
                {loading && (
                  <div className="absolute inset-0 bg-emerald-900/90 backdrop-blur-md flex flex-col items-center justify-center text-white p-6 text-center z-10">
                    <RefreshCcw className="animate-spin mb-4" size={48} />
                    <h3 className="text-xl font-bold tracking-tight">Analyzing Pathology</h3>
                  </div>
                )}
              </div>
              
              <input type="file" ref={fileInputRef} onChange={handleFileUpload} className="hidden" accept="image/*" />
            </div>

            {error && (
              <div className="bg-rose-50 p-4 rounded-2xl border border-rose-100 flex gap-3 text-rose-700">
                <AlertCircle className="shrink-0" />
                <div className="space-y-1">
                  <p className="text-sm font-bold">System Alert</p>
                  <p className="text-xs font-medium">{error}</p>
                </div>
              </div>
            )}
          </div>

          <div className="h-full">
            {!result ? (
              <div className="bg-neutral-100 border-2 border-dashed border-neutral-200 rounded-3xl h-full min-h-[400px] flex flex-col items-center justify-center p-12 text-center text-neutral-400">
                <Activity size={32} className="opacity-30" />
                <h3 className="font-bold text-lg text-neutral-600 mt-4">Diagnostics Hub</h3>
                <p className="text-sm mt-2 max-w-xs">Position the leaf in the frame and capture to begin.</p>
              </div>
            ) : (
              <div className="space-y-6">
                <div className="bg-white rounded-3xl p-8 shadow-xl border border-neutral-100 relative">
                  <div className="flex justify-between items-start">
                    <span className={`px-4 py-1.5 rounded-full text-[10px] font-black uppercase tracking-[0.2em] ${result.status === 'Healthy' ? 'bg-emerald-100 text-emerald-700' : 'bg-rose-100 text-rose-700'}`}>
                      {result.status}
                    </span>
                    <div className="text-right">
                      <p className="text-[10px] text-neutral-400 font-bold uppercase">AI Confidence</p>
                      <p className="text-xl font-black text-emerald-600">{result.confidence}</p>
                    </div>
                  </div>
                  
                  <h2 className="text-4xl font-black text-neutral-800 mt-4 leading-tight">{result.disease_name}</h2>
                  <p className="text-neutral-500 mt-2 font-medium italic">Agent: {result.cause}</p>

                  <div className="mt-8 flex gap-2 flex-wrap">
                    {result.symptoms.map((s, i) => (
                      <span key={i} className="px-3 py-1.5 bg-neutral-50 rounded-lg text-[11px] font-bold text-neutral-600 border border-neutral-100">
                        {s}
                      </span>
                    ))}
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="bg-emerald-50/50 p-6 rounded-3xl border border-emerald-100">
                    <div className="flex items-center gap-3 mb-4 text-emerald-800">
                      <Droplets size={20} className="text-emerald-500" />
                      <h4 className="font-black text-xs uppercase tracking-wider">Treatment</h4>
                    </div>
                    <ul className="space-y-2">
                      {result.treatment.map((t, i) => (
                        <li key={i} className="text-sm text-neutral-600 font-medium flex gap-2">
                          <CheckCircle2 size={14} className="text-emerald-400 mt-1 shrink-0" /> {t}
                        </li>
                      ))}
                    </ul>
                  </div>

                  <div className="bg-indigo-50/50 p-6 rounded-3xl border border-indigo-100">
                    <div className="flex items-center gap-3 mb-4 text-indigo-800">
                      <ShieldCheck size={20} className="text-indigo-500" />
                      <h4 className="font-black text-xs uppercase tracking-wider">Prevention</h4>
                    </div>
                    <ul className="space-y-2">
                      {result.prevention.map((p, i) => (
                        <li key={i} className="text-sm text-neutral-600 font-medium flex gap-2">
                          <CheckCircle2 size={14} className="text-indigo-400 mt-1 shrink-0" /> {p}
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
      <canvas ref={canvasRef} className="hidden" />
    </div>
  );
}
