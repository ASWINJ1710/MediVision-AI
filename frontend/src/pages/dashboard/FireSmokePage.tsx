
import { useEffect, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Clock3,
  Flame,
  Cloud,
  Loader2,
  RefreshCw,
  ShieldAlert,
  Upload,
  Video,
  XCircle,
} from "lucide-react";

import {
  uploadFireSmokeVideo,
  getHospitalOperationsAnalyses,
  type HospitalOperationsAnalysis,
} from "../../api/hospitalOperations";

export default function FireSmokePage() {
  const [file, setFile] = useState<File | null>(null);
  const [analyses, setAnalyses] = useState<HospitalOperationsAnalysis[]>([]);
  const [selected, setSelected] =
    useState<HospitalOperationsAnalysis | null>(null);
  const [loading, setLoading] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");

  const fireStats = selected?.result?.detection_statistics || {};
  const trackingStats = selected?.result?.tracking_statistics || {};
  const alerts = selected?.result?.alerts || [];
  const videoUrl = selected?.result?.processed_video;

  async function loadAnalyses() {
    setRefreshing(true);

    try {
      const data = await getHospitalOperationsAnalyses();
      const fireAnalyses = data.filter(
        (item) => item.feature === "fire_smoke"
      );

      setAnalyses(fireAnalyses);

      if (selected) {
        const updated = fireAnalyses.find(
          (item) => item.id === selected.id
        );

        if (updated) setSelected(updated);
      }
    } catch {
      setError("Unable to load Fire & Smoke analysis history.");
    } finally {
      setRefreshing(false);
    }
  }

  useEffect(() => {
    loadAnalyses();
  }, []);

  async function handleUpload() {
    if (!file) {
      setError("Please select a video first.");
      return;
    }

    setLoading(true);
    setError("");
    setSelected(null);

    try {
      const result = await uploadFireSmokeVideo(file);

      setSelected(result);

      setAnalyses((previous) => [
        result,
        ...previous.filter((item) => item.id !== result.id),
      ]);

      if (result.status === "failed") {
        setError(result.error_message || "Video processing failed.");
      }
    } catch (err: any) {
      setError(
        err?.response?.data?.error_message ||
          err?.response?.data?.detail ||
          err?.message ||
          "Fire & Smoke processing failed."
      );

      await loadAnalyses();
    } finally {
      setLoading(false);
    }
  }

  function formatDate(value: string) {
    return new Date(value).toLocaleString();
  }

  function mediaUrl(path: string) {
    if (!path) return "";

    if (path.startsWith("http://") || path.startsWith("https://")) {
      return path;
    }

    return `${window.location.protocol}//${window.location.hostname}:8000${path}`;
  }

  return (
    <div className="space-y-6 text-white">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-center">
        <div>
          <div className="mb-2 flex items-center gap-2 text-orange-400">
            <Flame size={20} />
            <span className="text-xs font-semibold uppercase tracking-[0.2em]">
              Hospital Operations Intelligence
            </span>
          </div>

          <h1 className="text-3xl font-bold">
            Fire & Smoke Detection
          </h1>

          <p className="mt-2 text-sm text-gray-400">
            AI-powered fire and smoke detection with object tracking and
            video analysis.
          </p>
        </div>

        <button
          onClick={loadAnalyses}
          disabled={refreshing}
          className="flex items-center justify-center gap-2 rounded-xl border border-white/10 bg-white/5 px-4 py-3 text-sm hover:bg-white/10 disabled:opacity-50"
        >
          <RefreshCw
            size={16}
            className={refreshing ? "animate-spin" : ""}
          />
          Refresh History
        </button>
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        <StatCard
          icon={<Flame className="text-red-400" />}
          label="Peak Fire Detections"
          value={fireStats.peak_fire ?? "--"}
        />

        <StatCard
          icon={<Cloud className="text-orange-400" />}
          label="Peak Smoke Detections"
          value={fireStats.peak_smoke ?? "--"}
        />

        <StatCard
          icon={<ShieldAlert className="text-blue-400" />}
          label="Tracked Objects"
          value={
            trackingStats.unique_fire_tracks !== undefined
              ? Number(trackingStats.unique_fire_tracks) +
                Number(trackingStats.unique_smoke_tracks || 0)
              : "--"
          }
        />
      </div>

      <div className="grid gap-6 xl:grid-cols-[1fr_1.2fr]">
        <section className="rounded-2xl border border-white/10 bg-white/[0.03] p-5">
          <h2 className="mb-4 flex items-center gap-2 text-lg font-semibold">
            <Upload size={19} className="text-orange-400" />
            Upload Hospital Video
          </h2>

          <label className="flex min-h-48 cursor-pointer flex-col items-center justify-center rounded-xl border border-dashed border-white/20 bg-black/20 p-6 text-center transition hover:border-orange-400/60">
            <Video size={34} className="mb-3 text-gray-400" />

            <span className="font-medium">
              {file ? file.name : "Choose a video file"}
            </span>

            <span className="mt-2 text-xs text-gray-500">
              MP4, MOV, AVI, MKV or WEBM
            </span>

            <input
              type="file"
              accept="video/mp4,video/quicktime,video/x-msvideo,video/x-matroska,video/webm,.mp4,.mov,.avi,.mkv,.webm"
              className="hidden"
              onChange={(event) => {
                setFile(event.target.files?.[0] || null);
                setError("");
              }}
            />
          </label>

          {file && (
            <div className="mt-3 flex items-center justify-between rounded-lg bg-white/5 p-3 text-sm">
              <span className="truncate text-gray-300">
                {file.name}
              </span>

              <button
                onClick={() => setFile(null)}
                className="ml-3 text-gray-400 hover:text-red-400"
                aria-label="Remove selected video"
              >
                <XCircle size={18} />
              </button>
            </div>
          )}

          <button
            onClick={handleUpload}
            disabled={!file || loading}
            className="mt-5 flex w-full items-center justify-center gap-2 rounded-xl bg-orange-500 px-5 py-3 font-semibold text-white transition hover:bg-orange-600 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loading ? (
              <>
                <Loader2 size={18} className="animate-spin" />
                Processing Video...
              </>
            ) : (
              <>
                <Flame size={18} />
                Start Fire & Smoke Detection
              </>
            )}
          </button>

          {loading && (
            <p className="mt-3 text-center text-xs text-orange-300">
              Processing runs directly on the backend. Please keep this
              page open until the request finishes.
            </p>
          )}

          {error && (
            <div className="mt-4 rounded-xl border border-red-500/30 bg-red-500/10 p-3 text-sm text-red-300">
              {error}
            </div>
          )}
        </section>

        <section className="rounded-2xl border border-white/10 bg-white/[0.03] p-5">
          <h2 className="mb-4 text-lg font-semibold">
            Analysis Result
          </h2>

          {!selected ? (
            <div className="flex min-h-56 flex-col items-center justify-center text-center text-gray-500">
              <Video size={42} className="mb-3 opacity-40" />
              <p>No analysis selected</p>
              <p className="mt-1 text-xs">
                Upload a video or select a previous analysis.
              </p>
            </div>
          ) : (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <span className="text-sm text-gray-400">
                  Analysis #{selected.id}
                </span>

                <StatusBadge status={selected.status} />
              </div>

              {selected.status === "completed" && (
                <>
                  <div className="grid grid-cols-2 gap-3">
                    <div className="rounded-xl bg-red-500/10 p-3">
                      <p className="text-xs text-red-300">
                        Unique Fire IDs
                      </p>

                      <p className="mt-1 text-2xl font-bold">
                        {trackingStats.unique_fire_tracks ?? 0}
                      </p>
                    </div>

                    <div className="rounded-xl bg-orange-500/10 p-3">
                      <p className="text-xs text-orange-300">
                        Unique Smoke IDs
                      </p>

                      <p className="mt-1 text-2xl font-bold">
                        {trackingStats.unique_smoke_tracks ?? 0}
                      </p>
                    </div>
                  </div>

                  {videoUrl && (
                    <div>
                      <h3 className="mb-2 text-sm font-semibold">
                        Processed Video
                      </h3>

                      <video
                        key={videoUrl}
                        src={mediaUrl(videoUrl)}
                        controls
                        playsInline
                        className="max-h-80 w-full rounded-xl bg-black"
                      />
                    </div>
                  )}

                  <div>
                    <h3 className="mb-2 text-sm font-semibold">
                      Detection Alerts ({alerts.length})
                    </h3>

                    <div className="max-h-48 space-y-2 overflow-y-auto">
                      {alerts.length === 0 ? (
                        <p className="rounded-lg bg-white/5 p-3 text-sm text-gray-400">
                          No tracked fire or smoke events were recorded.
                        </p>
                      ) : (
                        alerts.map((alert: any) => (
                          <div
                            key={alert.event_id}
                            className="flex items-center justify-between gap-3 rounded-lg bg-white/5 p-3 text-sm"
                          >
                            <div className="flex items-center gap-2">
                              <AlertTriangle
                                size={16}
                                className={
                                  alert.type === "FIRE"
                                    ? "text-red-400"
                                    : "text-orange-400"
                                }
                              />

                              <div>
                                <p className="font-semibold">
                                  {alert.type} · {alert.tracking_id}
                                </p>

                                <p className="text-xs text-gray-500">
                                  {alert.timestamp || "Timestamp unavailable"}
                                </p>
                              </div>
                            </div>

                            <span className="text-xs text-gray-400">
                              {(Number(alert.confidence || 0) * 100).toFixed(1)}%
                            </span>
                          </div>
                        ))
                      )}
                    </div>
                  </div>
                </>
              )}

              {selected.status === "failed" && (
                <div className="rounded-xl border border-red-500/20 bg-red-500/10 p-4 text-sm text-red-300">
                  {selected.error_message || "Processing failed."}
                </div>
              )}

              <p className="text-xs text-gray-500">
                <Clock3 size={13} className="mr-1 inline" />
                {formatDate(selected.created_at)}
              </p>
            </div>
          )}
        </section>
      </div>

      <section className="rounded-2xl border border-white/10 bg-white/[0.03] p-5">
        <h2 className="mb-4 text-lg font-semibold">
          Analysis History
        </h2>

        {analyses.length === 0 ? (
          <p className="py-8 text-center text-sm text-gray-500">
            No Fire & Smoke analyses found.
          </p>
        ) : (
          <div className="space-y-2">
            {analyses.map((analysis) => (
              <button
                key={analysis.id}
                onClick={() => setSelected(analysis)}
                className={`flex w-full flex-col justify-between gap-3 rounded-xl border p-4 text-left transition sm:flex-row sm:items-center ${
                  selected?.id === analysis.id
                    ? "border-orange-400/50 bg-orange-500/10"
                    : "border-white/10 bg-black/10 hover:bg-white/5"
                }`}
              >
                <div>
                  <p className="font-medium">
                    Analysis #{analysis.id}
                  </p>

                  <p className="mt-1 text-xs text-gray-500">
                    {formatDate(analysis.created_at)}
                  </p>
                </div>

                <StatusBadge status={analysis.status} />
              </button>
            ))}
          </div>
        )}
      </section>

      <p className="text-xs leading-relaxed text-gray-500">
        AI detection is an assistance feature. It does not replace
        certified fire alarms, smoke detectors, or emergency response
        procedures.
      </p>
    </div>
  );
}

function StatCard({
  icon,
  label,
  value,
}: {
  icon: React.ReactNode;
  label: string;
  value: string | number;
}) {
  return (
    <div className="rounded-2xl border border-white/10 bg-white/[0.03] p-5">
      <div className="mb-3 flex items-center gap-2">{icon}</div>
      <p className="text-sm text-gray-400">{label}</p>
      <p className="mt-2 text-3xl font-bold">{value}</p>
    </div>
  );
}

function StatusBadge({ status }: { status: string }) {
  const normalized = status.toLowerCase();

  const styles: Record<string, string> = {
    completed: "bg-green-500/10 text-green-400 border-green-500/20",
    failed: "bg-red-500/10 text-red-400 border-red-500/20",
    processing: "bg-orange-500/10 text-orange-400 border-orange-500/20",
    queued: "bg-blue-500/10 text-blue-400 border-blue-500/20",
    uploaded: "bg-gray-500/10 text-gray-400 border-gray-500/20",
  };

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold ${
        styles[normalized] || styles.uploaded
      }`}
    >
      {normalized === "completed" ? (
        <CheckCircle2 size={13} />
      ) : normalized === "failed" ? (
        <XCircle size={13} />
      ) : normalized === "processing" ? (
        <Loader2 size={13} className="animate-spin" />
      ) : (
        <Clock3 size={13} />
      )}

      {status.toUpperCase()}
    </span>
  );
}
