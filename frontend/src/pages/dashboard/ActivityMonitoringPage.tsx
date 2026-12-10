import { useState } from "react";
import axios from "axios";
import {
  Activity,
  CheckCircle2,
  Clock,
  FileVideo,
  Play,
  Upload,
  Video,
} from "lucide-react";
import api from "../../api/client";

interface ActivityAnalysis {
  id: number;
  status: string;
  result?: {
    total_frames?: number;
    fps?: number;
    width?: number;
    height?: number;
    annotated_video_url?: string;
  };
}

function ActivityMonitoringPage() {
  const [file, setFile] = useState<File | null>(null);
  const [analysis, setAnalysis] = useState<ActivityAnalysis | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [progressMessage, setProgressMessage] = useState("");

  const handleUpload = async () => {
    if (!file) {
      setError("Please select a hospital video first.");
      return;
    }

    setLoading(true);
    setError("");
    setAnalysis(null);
    setProgressMessage("Uploading video and processing activities...");

    const formData = new FormData();
    formData.append("video", file);

    try {
      const response = await api.post<ActivityAnalysis>(
        "patient-safety/activity-monitoring/upload/",
        formData,
        { timeout: 0 }
      );

      setAnalysis(response.data);
      setProgressMessage("Activity analysis completed successfully.");
    } catch (err: unknown) {
      if (axios.isAxiosError(err)) {
        setError(
          err.response?.data?.detail ||
            err.response?.data?.video?.[0] ||
            err.message ||
            "Unable to process the video."
        );
      } else {
        setError("An unexpected error occurred while processing the video.");
      }

      setProgressMessage("");
    } finally {
      setLoading(false);
    }
  };

  const videoPath = analysis?.result?.annotated_video_url;
  const videoUrl = videoPath
    ? new URL(videoPath, window.location.origin).toString()
    : "";

  const metrics = [
    {
      label: "Total Frames",
      value: analysis?.result?.total_frames ?? "--",
      icon: FileVideo,
    },
    {
      label: "Frame Rate",
      value: analysis?.result?.fps
        ? `${analysis.result.fps.toFixed(2)} FPS`
        : "--",
      icon: Activity,
    },
    {
      label: "Resolution",
      value:
        analysis?.result?.width && analysis?.result?.height
          ? `${analysis.result.width} × ${analysis.result.height}`
          : "--",
      icon: Video,
    },
    {
      label: "Analysis Status",
      value: analysis?.status ?? "Waiting",
      icon: CheckCircle2,
    },
  ];

  return (
    <div className="space-y-6">
      <section className="rounded-2xl border border-slate-800 bg-slate-900 p-6">
        <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
          <div>
            <div className="mb-3 flex items-center gap-2 text-sm font-medium text-sky-400">
              <Activity size={17} />
              PATIENT SAFETY INTELLIGENCE
            </div>

            <h1 className="text-2xl font-semibold text-white md:text-3xl">
              Patient Activity Monitoring
            </h1>

            <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-400">
              Analyze uploaded hospital videos to identify patient activities
              such as walking, sitting, standing, and lying down.
            </p>
          </div>

          <div className="flex items-center gap-2 self-start rounded-full border border-emerald-500/20 bg-emerald-500/10 px-3 py-2 text-xs text-emerald-400">
            <span className="h-2 w-2 rounded-full bg-emerald-400" />
            Video Analysis Engine
          </div>
        </div>
      </section>

      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {metrics.map((metric) => {
          const Icon = metric.icon;

          return (
            <div
              key={metric.label}
              className="rounded-2xl border border-slate-800 bg-slate-900 p-5"
            >
              <div className="mb-4 flex items-center justify-between">
                <span className="text-sm text-slate-400">
                  {metric.label}
                </span>
                <Icon size={19} className="text-sky-400" />
              </div>

              <p className="text-xl font-semibold text-white">
                {metric.value}
              </p>
            </div>
          );
        })}
      </section>

      <section className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        <div className="rounded-2xl border border-slate-800 bg-slate-900 p-6">
          <div className="mb-5 flex items-center gap-3">
            <div className="rounded-xl bg-sky-500/10 p-3 text-sky-400">
              <Upload size={21} />
            </div>

            <div>
              <h2 className="font-semibold text-white">Upload Hospital Video</h2>
              <p className="mt-1 text-xs text-slate-400">
                Select a video for activity analysis
              </p>
            </div>
          </div>

          <label className="flex min-h-44 cursor-pointer flex-col items-center justify-center rounded-xl border border-dashed border-slate-700 bg-slate-950/60 p-6 text-center transition hover:border-sky-500">
            <FileVideo size={34} className="mb-3 text-sky-400" />

            <span className="text-sm font-medium text-white">
              {file ? file.name : "Choose a video file"}
            </span>

            <span className="mt-2 text-xs text-slate-500">
              MP4, MOV, AVI, MKV or WEBM · Maximum 500 MB
            </span>

            <input
              type="file"
              accept="video/mp4,video/quicktime,video/x-msvideo,video/x-matroska,video/webm"
              className="hidden"
              disabled={loading}
              onChange={(event) => {
                setFile(event.target.files?.[0] ?? null);
                setAnalysis(null);
                setError("");
                setProgressMessage("");
              }}
            />
          </label>

          {file && (
            <div className="mt-3 flex items-center justify-between text-xs text-slate-400">
              <span>Selected video</span>
              <span>{(file.size / (1024 * 1024)).toFixed(1)} MB</span>
            </div>
          )}

          <button
            type="button"
            onClick={handleUpload}
            disabled={!file || loading}
            className="mt-5 flex w-full items-center justify-center gap-2 rounded-xl bg-sky-500 px-5 py-3 text-sm font-semibold text-white transition hover:bg-sky-400 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loading ? (
              <>
                <Clock size={17} className="animate-spin" />
                Processing Video...
              </>
            ) : (
              <>
                <Play size={17} />
                Start Activity Analysis
              </>
            )}
          </button>

          {progressMessage && (
            <p className="mt-4 text-sm text-sky-400">{progressMessage}</p>
          )}

          {error && (
            <p className="mt-4 rounded-lg border border-red-500/20 bg-red-500/10 p-3 text-sm text-red-400">
              {error}
            </p>
          )}
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900 p-6">
          <div className="mb-5 flex items-center gap-3">
            <div className="rounded-xl bg-emerald-500/10 p-3 text-emerald-400">
              <Video size={21} />
            </div>

            <div>
              <h2 className="font-semibold text-white">Analysis Output</h2>
              <p className="mt-1 text-xs text-slate-400">
                Annotated activity monitoring video
              </p>
            </div>
          </div>

          {videoUrl ? (
            <video
              key={videoUrl}
              src={videoUrl}
              controls
              className="aspect-video w-full rounded-xl bg-black"
            />
          ) : (
            <div className="flex aspect-video flex-col items-center justify-center rounded-xl border border-slate-800 bg-slate-950/60 text-center">
              <Video size={38} className="mb-3 text-slate-600" />
              <p className="text-sm text-slate-400">
                Annotated video will appear here
              </p>
              <p className="mt-1 text-xs text-slate-600">
                Upload a video to begin
              </p>
            </div>
          )}

          {analysis && (
            <p className="mt-4 text-xs text-emerald-400">
              Analysis ID: {analysis.id} · {analysis.status}
            </p>
          )}
        </div>
      </section>

      <section className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
        <h3 className="font-semibold text-white">Supported Activity Classes</h3>

        <div className="mt-4 flex flex-wrap gap-2">
          {["Walking", "Sitting", "Standing", "Lying Down"].map((activity) => (
            <span
              key={activity}
              className="rounded-full border border-slate-700 bg-slate-950 px-4 py-2 text-xs text-slate-300"
            >
              {activity}
            </span>
          ))}
        </div>

        <p className="mt-4 text-xs leading-5 text-slate-500">
          Activity labels are supported by the detection engine. This page
          currently displays video processing metrics; it does not report
          activity counts.
        </p>
      </section>
    </div>
  );
}

export default ActivityMonitoringPage;
