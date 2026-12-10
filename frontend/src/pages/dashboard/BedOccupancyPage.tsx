
import { useRef, useState } from "react";
import {
  Activity,
  BedDouble,
  CheckCircle2,
  CircleAlert,
  Film,
  Upload,
  Users,
  Video,
} from "lucide-react";
import api from "../../api/client";

interface BedOccupancyResult {
  total_frames: number;
  total_beds: number;
  occupied_beds: number;
  available_beds: number;
  occupancy_rate: number;
  people_detected: number;
  maximum_beds_detected: number;
  maximum_occupied_beds: number;
  output_video: string;
  annotated_video_url: string;
}

interface BedOccupancyAnalysis {
  id: number;
  feature: string;
  status: string;
  result: BedOccupancyResult;
  error_message: string;
}

function BedOccupancyPage() {
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [analysis, setAnalysis] =
    useState<BedOccupancyAnalysis | null>(null);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");

  const handleUpload = async (file?: File) => {
    if (!file) return;

    if (!file.type.startsWith("video/")) {
      setMessage("Please select a valid video file.");
      return;
    }

    const formData = new FormData();
    formData.append("video", file);

    setLoading(true);
    setMessage("Uploading and processing hospital video...");
    setAnalysis(null);

    try {
      const response = await api.post<BedOccupancyAnalysis>(
        "patient-safety/bed-occupancy/upload/",
        formData,
        { timeout: 0 }
      );

      setAnalysis(response.data);
      setMessage("Video analysis completed successfully.");
    } catch (error: unknown) {
      const detail =
        (
          error as {
            response?: {
              data?: { detail?: string; error_message?: string };
            };
          }
        )?.response?.data?.detail ||
        "Video processing failed. Please try again.";

      setMessage(detail);
    } finally {
      setLoading(false);
    }
  };

  const result = analysis?.result;

  const videoUrl = result?.annotated_video_url
    ? new URL(
        result.annotated_video_url,
        api.defaults.baseURL
          ? new URL(api.defaults.baseURL, window.location.origin).origin
          : window.location.origin
      ).toString()
    : "";

  return (
    <div className="space-y-5">
      <section className="overview-welcome">
        <span className="overview-eyebrow">
          PATIENT SAFETY INTELLIGENCE / BED OCCUPANCY
        </span>
        <h1>Bed Occupancy Monitoring</h1>
        <p>
          AI-powered hospital bed monitoring using YOLO26 and automated
          video analysis.
        </p>
      </section>

      <section className="rounded-xl border border-slate-800 bg-[#0f172a]/90 p-5 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <Film className="w-6 h-6 text-sky-400" />
          <div>
            <h2 className="text-sm font-semibold text-white">
              Hospital Video Upload
            </h2>
            <p className="text-xs text-slate-400">
              Upload a ward recording for bed occupancy analysis.
            </p>
          </div>
        </div>

        <input
          ref={fileInputRef}
          type="file"
          accept="video/*"
          className="hidden"
          onChange={(event) => handleUpload(event.target.files?.[0])}
        />

        <button
          type="button"
          disabled={loading}
          onClick={() => fileInputRef.current?.click()}
          className="inline-flex items-center gap-2 rounded-lg bg-sky-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-sky-500 disabled:opacity-50"
        >
          <Upload size={17} />
          {loading ? "Processing..." : "Upload Hospital Video"}
        </button>
      </section>

      {message && (
        <div className="rounded-lg border border-slate-700 bg-slate-900 p-3 text-sm text-slate-300">
          {loading ? (
            <Activity className="mr-2 inline animate-spin text-sky-400" size={17} />
          ) : (
            <CheckCircle2 className="mr-2 inline text-emerald-400" size={17} />
          )}
          {message}
        </div>
      )}

      {loading && (
        <div className="rounded-xl border border-slate-800 bg-[#0f172a] p-8 text-center">
          <Activity className="mx-auto mb-3 animate-pulse text-sky-400" size={32} />
          <h3 className="font-semibold text-white">
            Analysing Hospital Video
          </h3>
          <p className="mt-1 text-sm text-slate-400">
            Detecting people, beds and occupancy status. Please wait.
          </p>
        </div>
      )}

      {result && (
        <>
          <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <MetricCard
              title="Total Beds"
              value={result.total_beds}
              icon={<BedDouble size={21} />}
              color="text-sky-400"
            />
            <MetricCard
              title="Occupied Beds"
              value={result.occupied_beds}
              icon={<Users size={21} />}
              color="text-amber-400"
            />
            <MetricCard
              title="Available Beds"
              value={result.available_beds}
              icon={<CheckCircle2 size={21} />}
              color="text-emerald-400"
            />
            <MetricCard
              title="Occupancy Rate"
              value={`${result.occupancy_rate}%`}
              icon={<Activity size={21} />}
              color="text-violet-400"
            />
          </section>

          <section className="rounded-xl border border-slate-800 bg-[#0f172a]/90 p-5 space-y-4">
            <h2 className="text-sm font-semibold text-white">
              Analysis Summary
            </h2>

            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
              <SummaryItem label="Analysis ID" value={`#${analysis?.id}`} />
              <SummaryItem label="Frames Processed" value={result.total_frames} />
              <SummaryItem label="People Detected" value={result.people_detected} />
              <SummaryItem label="Maximum Beds Detected" value={result.maximum_beds_detected} />
              <SummaryItem label="Maximum Occupied Beds" value={result.maximum_occupied_beds} />
              <SummaryItem label="Status" value={analysis?.status ?? "Completed"} />
            </div>
          </section>

          <section className="rounded-xl border border-slate-800 bg-[#0f172a]/90 p-5 space-y-4">
            <div className="flex items-center gap-2">
              <Video className="text-sky-400" size={20} />
              <h2 className="text-sm font-semibold text-white">
                Annotated Hospital Video
              </h2>
            </div>

            {videoUrl ? (
              <video
                key={videoUrl}
                src={videoUrl}
                controls
                className="w-full rounded-lg border border-slate-800 bg-black"
              >
                Your browser does not support video playback.
              </video>
            ) : (
              <div className="text-sm text-slate-400">
                Annotated video URL is not available.
              </div>
            )}

            {videoUrl && (
              <a
                href={videoUrl}
                target="_blank"
                rel="noreferrer"
                className="inline-block text-sm text-sky-400 hover:underline"
              >
                Open annotated video in new tab
              </a>
            )}
          </section>

          <div className="rounded-lg border border-amber-500/30 bg-amber-500/5 p-3 text-xs text-amber-200">
            <CircleAlert className="mr-2 inline" size={15} />
            AI-generated occupancy estimates are intended for monitoring
            support and require human verification.
          </div>
        </>
      )}
    </div>
  );
}

function MetricCard({
  title,
  value,
  icon,
  color,
}: {
  title: string;
  value: string | number;
  icon: React.ReactNode;
  color: string;
}) {
  return (
    <div className="rounded-xl border border-slate-800 bg-[#0f172a]/90 p-4">
      <div className={`mb-3 ${color}`}>{icon}</div>
      <p className="text-xs text-slate-400">{title}</p>
      <p className="mt-1 text-2xl font-bold text-white">{value}</p>
    </div>
  );
}

function SummaryItem({
  label,
  value,
}: {
  label: string;
  value: string | number;
}) {
  return (
    <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
      <p className="text-xs text-slate-400">{label}</p>
      <p className="mt-1 text-sm font-semibold text-slate-100">{value}</p>
    </div>
  );
}

export default BedOccupancyPage;
