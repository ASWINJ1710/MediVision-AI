import { useEffect, useRef, useState, type MouseEvent } from "react";
import {
  Activity,
  AlertTriangle,
  Download,
  Film,
  FolderOpen,
  Pause,
  Play,
  RotateCcw,
  Save,
  ShieldCheck,
  Square,
  Trash2,
  Upload,
} from "lucide-react";
import api from "../../api/client";

interface TrackAssessment {
  track_id: number;
  alert_state: "NORMAL" | "MONITORING" | "POSSIBLE FALL" | "FALL DETECTED";
  activity: string;
  posture: string;
  zone_location: string;
  fall_risk_score: number;
  detection_confidence: number;
}

interface FallEventRecord {
  event_id: string;
  track_id: number;
  alert_state: string;
  video_timestamp_sec: number;
  fall_risk_score: number;
  snapshot_url: string | null;
}

interface EngineStatus {
  analysis_id: number | null;
  stream_state: string;
  speed: number;
  frame_index: number;
  timestamp_sec: number;
  metadata: {
    filename: string;
    width: number;
    height: number;
    fps: number;
    frame_count: number;
    duration_sec: number;
  } | null;
  alert_status: {
    alert_state: string;
    highest_risk_score: number;
    advisory_note: string;
  };
  assessments: TrackAssessment[];
  zones: Array<{ name: string; zone_type: "bed" | "floor" }>;
  events: FallEventRecord[];
  analytics: {
    total_videos_processed: number;
    total_people_detected: number;
    total_possible_falls: number;
    total_confirmed_falls: number;
    processing_fps: number;
  };
  has_annotated_video: boolean;
}

function PatientSafetyPage() {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const dragStartRef = useRef<{ x: number; y: number } | null>(null);

  const [uploadMsg, setUploadMsg] = useState<string>("");
  const [status, setStatus] = useState<EngineStatus | null>(null);
  const [zoneType, setZoneType] = useState<"bed" | "floor">("bed");
  const [zoneName, setZoneName] = useState<string>("main_bed");
  const [profileName, setProfileName] = useState<string>("ward_cam_01");
  const [speed, setSpeed] = useState<string>("1.0");

  const fetchStatus = async () => {
    try {
      const res = await api.get<EngineStatus>("patient-safety/fall-detection/status/");
      setStatus(res.data);
    } catch {
      // Ignore transient polling errors
    }
  };

  useEffect(() => {
    fetchStatus();
    const timer = window.setInterval(fetchStatus, 500);
    return () => window.clearInterval(timer);
  }, []);

  const handleUpload = async (file: File | undefined) => {
    if (!file) return;
    const formData = new FormData();
    formData.append("video", file);
    setUploadMsg("Uploading & validating MP4...");
    try {
      const res = await api.post("patient-safety/fall-detection/upload/", formData, {
        headers: { "Content-Type": "multipart/form-data" },
        timeout: 60000,
      });
      const m = res.data.metadata;
      setUploadMsg(
        `Loaded ${m.filename} (${m.width}x${m.height} @ ${m.fps} FPS, ${m.duration_sec}s)`
      );
      await fetchStatus();
    } catch (err: unknown) {
      const detail =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ||
        "Upload failed. Ensure a valid .mp4 file is selected.";
      setUploadMsg(detail);
    }
  };

  const sendControl = async (action: "play" | "pause" | "stop" | "restart") => {
    await api.post(`patient-safety/fall-detection/control/${action}/`);
    await fetchStatus();
  };

  const handleSpeedChange = async (newSpeed: string) => {
    setSpeed(newSpeed);
    await api.post("patient-safety/fall-detection/speed/", {
      speed: parseFloat(newSpeed),
    });
  };

  const handleCanvasMouseDown = (e: MouseEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    canvas.width = rect.width;
    canvas.height = rect.height;
    dragStartRef.current = { x: e.clientX - rect.left, y: e.clientY - rect.top };
  };

  const handleCanvasMouseMove = (e: MouseEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    const start = dragStartRef.current;
    if (!canvas || !start) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    const rect = canvas.getBoundingClientRect();
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.strokeStyle = "#38bdf8";
    ctx.lineWidth = 2;
    ctx.strokeRect(
      start.x,
      start.y,
      e.clientX - rect.left - start.x,
      e.clientY - rect.top - start.y
    );
  };

  const handleCanvasMouseUp = async (e: MouseEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    const start = dragStartRef.current;
    if (!canvas || !start) return;
    canvas.getContext("2d")?.clearRect(0, 0, canvas.width, canvas.height);

    const rect = canvas.getBoundingClientRect();
    const x1 = Math.max(0, Math.min(1, start.x / rect.width));
    const y1 = Math.max(0, Math.min(1, start.y / rect.height));
    const x2 = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
    const y2 = Math.max(0, Math.min(1, (e.clientY - rect.top) / rect.height));
    dragStartRef.current = null;

    if (Math.abs(x2 - x1) < 0.02 || Math.abs(y2 - y1) < 0.02) return;
    await api.post("patient-safety/fall-detection/zones/", {
      name: zoneName.trim() || `${zoneType}_1`,
      zone_type: zoneType,
      x1,
      y1,
      x2,
      y2,
    });
    await fetchStatus();
  };

  const alertState = status?.alert_status.alert_state ?? "NORMAL";
  const alertColors =
    alertState === "FALL DETECTED"
      ? "border-red-500/60 bg-red-500/15 text-red-300"
      : alertState === "POSSIBLE FALL"
        ? "border-amber-500/60 bg-amber-500/15 text-amber-300"
        : alertState === "MONITORING"
          ? "border-cyan-500/50 bg-cyan-500/15 text-cyan-300"
          : "border-emerald-500/40 bg-emerald-500/15 text-emerald-300";

  return (
    <div className="space-y-5">
      <section className="overview-welcome">
        <span className="overview-eyebrow">
          PATIENT SAFETY INTELLIGENCE / PATIENT FALL DETECTION
        </span>
        <h1>Patient Fall Detection (Video-as-Webcam)</h1>
        <p>
          YOLO26n-Pose + ByteTrack + Temporal Bed/Floor Fall Analyzer integrated with MediVision AI.
        </p>
      </section>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-5">
        {/* Left 2 Columns */}
        <div className="xl:col-span-2 space-y-4">
          {/* 1. Video Upload */}
          <div className="rounded-xl border border-slate-800 bg-[#0f172a]/90 p-4 flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <Film className="w-5 h-5 text-sky-400" />
              <div>
                <div className="text-sm font-semibold text-slate-100">
                  1. Video Input (MP4 Virtual Camera)
                </div>
                <div className="text-xs text-slate-400">
                  {uploadMsg ||
                    (status?.metadata
                      ? `${status.metadata.filename} (${status.metadata.width}x${status.metadata.height} @ ${status.metadata.fps} FPS)`
                      : "Upload a hospital ward MP4 video to start")}
                </div>
              </div>
            </div>
            <div>
              <input
                ref={fileInputRef}
                type="file"
                accept=".mp4"
                className="hidden"
                onChange={(e) => handleUpload(e.target.files?.[0])}
              />
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg text-xs font-semibold bg-sky-600 hover:bg-sky-500 text-white cursor-pointer"
              >
                <Upload className="w-4 h-4" /> Upload MP4
              </button>
            </div>
          </div>

          {/* 2. Video Preview & 3. Virtual Camera Controls */}
          <div className="rounded-xl border border-slate-800 bg-[#0f172a]/90 p-4 space-y-3">
            <div className="flex items-center justify-between text-xs font-mono text-slate-400">
              <span>2. LIVE PREVIEW (DRAG TO MARK BED / FLOOR ZONES)</span>
              <span>
                T: {(status?.timestamp_sec ?? 0).toFixed(2)}s | Frame: {status?.frame_index ?? 0} |{" "}
                {(status?.stream_state ?? "stopped").toUpperCase()}
              </span>
            </div>

            <div className="relative w-full min-h-[340px] rounded-lg overflow-hidden bg-slate-950 border border-slate-800 flex items-center justify-center">
              <img
                src="/api/v1/patient-safety/fall-detection/stream/"
                alt="Virtual Camera Feed"
                className="w-full block select-none"
              />
              <canvas
                ref={canvasRef}
                onMouseDown={handleCanvasMouseDown}
                onMouseMove={handleCanvasMouseMove}
                onMouseUp={handleCanvasMouseUp}
                className="absolute inset-0 w-full h-full cursor-crosshair"
              />
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => sendControl("play")}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-emerald-600 hover:bg-emerald-500 text-white cursor-pointer"
                >
                  <Play className="w-3.5 h-3.5" /> Play
                </button>
                <button
                  type="button"
                  onClick={() => sendControl("pause")}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs bg-slate-800 border border-slate-700 text-slate-100 hover:border-sky-400 cursor-pointer"
                >
                  <Pause className="w-3.5 h-3.5" /> Pause
                </button>
                <button
                  type="button"
                  onClick={() => sendControl("stop")}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs bg-slate-800 border border-slate-700 text-slate-100 hover:border-sky-400 cursor-pointer"
                >
                  <Square className="w-3.5 h-3.5" /> Stop
                </button>
                <button
                  type="button"
                  onClick={() => sendControl("restart")}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs bg-slate-800 border border-slate-700 text-slate-100 hover:border-sky-400 cursor-pointer"
                >
                  <RotateCcw className="w-3.5 h-3.5" /> Restart
                </button>
              </div>

              <div className="flex items-center gap-2 text-xs text-slate-400">
                <span>Speed:</span>
                <select
                  value={speed}
                  onChange={(e) => handleSpeedChange(e.target.value)}
                  className="bg-slate-800 border border-slate-700 rounded-lg px-2 py-1 text-slate-100"
                >
                  <option value="0.5">0.5x</option>
                  <option value="1.0">1.0x</option>
                  <option value="1.5">1.5x</option>
                  <option value="2.0">2.0x</option>
                </select>
              </div>
            </div>
          </div>

          {/* 5. Bed / Floor Zone Configuration */}
          <div className="rounded-xl border border-slate-800 bg-[#0f172a]/90 p-4 flex flex-wrap items-center gap-2 text-xs">
            <span className="font-semibold text-slate-200 mr-1">5. Bed / Floor Zones:</span>
            <select
              value={zoneType}
              onChange={(e) => setZoneType(e.target.value as "bed" | "floor")}
              className="bg-slate-800 border border-slate-700 rounded-lg px-2.5 py-1.5 text-slate-100"
            >
              <option value="bed">Bed Zone</option>
              <option value="floor">Floor Zone</option>
            </select>
            <input
              type="text"
              value={zoneName}
              onChange={(e) => setZoneName(e.target.value)}
              placeholder="Zone name"
              className="bg-slate-800 border border-slate-700 rounded-lg px-2.5 py-1.5 text-slate-100 w-28"
            />
            <input
              type="text"
              value={profileName}
              onChange={(e) => setProfileName(e.target.value)}
              placeholder="Camera profile"
              className="bg-slate-800 border border-slate-700 rounded-lg px-2.5 py-1.5 text-slate-100 w-32"
            />
            <button
              type="button"
              onClick={() =>
                api.post("patient-safety/fall-detection/zones/save/", {
                  profile_name: profileName,
                })
              }
              className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-slate-800 border border-slate-700 text-slate-100 hover:border-sky-400 cursor-pointer"
            >
              <Save className="w-3.5 h-3.5" /> Save
            </button>
            <button
              type="button"
              onClick={async () => {
                await api.post("patient-safety/fall-detection/zones/load/", {
                  profile_name: profileName,
                });
                await fetchStatus();
              }}
              className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-slate-800 border border-slate-700 text-slate-100 hover:border-sky-400 cursor-pointer"
            >
              <FolderOpen className="w-3.5 h-3.5" /> Load
            </button>
            <button
              type="button"
              onClick={async () => {
                await api.post("patient-safety/fall-detection/zones/clear/");
                await fetchStatus();
              }}
              className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-red-950/60 border border-red-700/50 text-red-200 cursor-pointer"
            >
              <Trash2 className="w-3.5 h-3.5" /> Clear
            </button>
          </div>
        </div>

        {/* Right Column */}
        <div className="space-y-4">
          {/* 7. Fall Detection Status */}
          <div className="rounded-xl border border-slate-800 bg-[#0f172a]/90 p-4 space-y-2">
            <div className="text-xs font-mono uppercase tracking-wider text-slate-400">
              7. Fall Detection Status
            </div>
            <div className={`rounded-lg px-3.5 py-2.5 border flex items-center justify-between font-bold text-sm ${alertColors}`}>
              <span className="flex items-center gap-2">
                {alertState === "FALL DETECTED" || alertState === "POSSIBLE FALL" ? (
                  <AlertTriangle className="w-4 h-4" />
                ) : (
                  <ShieldCheck className="w-4 h-4" />
                )}
                {alertState}
              </span>
              <span className="font-mono text-xs">
                Risk: {(status?.alert_status.highest_risk_score ?? 0).toFixed(2)}
              </span>
            </div>
            <p className="text-[11px] text-slate-400">
              {status?.alert_status.advisory_note ||
                "Decision-support notification only; not a substitute for clinical assessment."}
            </p>
          </div>

          {/* 9. Analytics & Exports */}
          <div className="rounded-xl border border-slate-800 bg-[#0f172a]/90 p-4 space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-mono uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                <Activity className="w-3.5 h-3.5 text-sky-400" /> 9. Analytics
              </span>
              <div className="flex gap-2">
                <a
                  href="/api/v1/patient-safety/fall-detection/export/csv/"
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-xs bg-slate-800 border border-slate-700 text-slate-100 hover:border-sky-400"
                >
                  <Download className="w-3 h-3" /> CSV
                </a>
                <a
                  href="/api/v1/patient-safety/fall-detection/export/video/"
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-xs bg-slate-800 border border-slate-700 text-slate-100 hover:border-sky-400"
                >
                  <Download className="w-3 h-3" /> MP4
                </a>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-2 text-xs">
              <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-2.5">
                <div className="text-slate-400">Videos / People</div>
                <div className="font-mono text-base font-bold text-slate-100">
                  {status?.analytics.total_videos_processed ?? 0} /{" "}
                  {status?.analytics.total_people_detected ?? 0}
                </div>
              </div>
              <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-2.5">
                <div className="text-slate-400">Processing FPS</div>
                <div className="font-mono text-base font-bold text-sky-400">
                  {(status?.analytics.processing_fps ?? 0).toFixed(1)}
                </div>
              </div>
              <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-2.5">
                <div className="text-slate-400">Possible Falls</div>
                <div className="font-mono text-base font-bold text-amber-300">
                  {status?.analytics.total_possible_falls ?? 0}
                </div>
              </div>
              <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-2.5">
                <div className="text-slate-400">Confirmed Falls</div>
                <div className="font-mono text-base font-bold text-red-400">
                  {status?.analytics.total_confirmed_falls ?? 0}
                </div>
              </div>
            </div>
          </div>

          {/* 4 & 6. Detection Results & Patient Tracking */}
          <div className="rounded-xl border border-slate-800 bg-[#0f172a]/90 p-4 space-y-2">
            <div className="text-xs font-mono uppercase tracking-wider text-slate-400">
              4 &amp; 6. Patient Tracking
            </div>
            <div className="max-h-40 overflow-y-auto text-xs space-y-1.5">
              {!status?.assessments.length ? (
                <div className="text-slate-400">No active tracked patients.</div>
              ) : (
                status.assessments.map((p) => (
                  <div
                    key={p.track_id}
                    className="flex items-center justify-between rounded-lg bg-slate-950/70 border border-slate-800 px-3 py-2"
                  >
                    <span className="font-mono text-slate-200">
                      ID #{p.track_id} ({p.posture}, {p.zone_location})
                    </span>
                    <span className="font-mono text-sky-300">
                      {p.alert_state} ({p.fall_risk_score.toFixed(2)})
                    </span>
                  </div>
                ))
              )}
            </div>
          </div>

          {/* 8. Alert History */}
          <div className="rounded-xl border border-slate-800 bg-[#0f172a]/90 p-4 space-y-2">
            <div className="text-xs font-mono uppercase tracking-wider text-slate-400">
              8. Alert History
            </div>
            <div className="max-h-44 overflow-y-auto text-xs space-y-1.5">
              {!status?.events.length ? (
                <div className="text-slate-400">No fall events recorded yet.</div>
              ) : (
                status.events.map((ev) => (
                  <div
                    key={ev.event_id}
                    className="flex items-center justify-between rounded-lg bg-slate-950/70 border border-slate-800 px-3 py-2"
                  >
                    <div>
                      <span className="font-mono text-slate-200">
                        #{ev.track_id} @ {ev.video_timestamp_sec.toFixed(2)}s
                      </span>
                      <span className="ml-2 text-red-300 font-semibold">{ev.alert_state}</span>
                    </div>
                    {ev.snapshot_url && (
                      <a
                        href={ev.snapshot_url}
                        target="_blank"
                        rel="noreferrer"
                        className="text-sky-400 hover:underline"
                      >
                        Snapshot
                      </a>
                    )}
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default PatientSafetyPage;
