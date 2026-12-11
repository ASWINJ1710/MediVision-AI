
import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type CSSProperties,
} from "react";

import {
  Activity,
  AlertCircle,
  CheckCircle2,
  Clock3,
  FileVideo,
  RefreshCw,
  ShieldAlert,
  Upload,
  Users,
  Video,
} from "lucide-react";

import {
  uploadCrowdQueueVideo,
  getHospitalOperationsAnalyses,
  getCrowdQueueLiveFrame,
  type HospitalOperationsAnalysis,
} from "../../api/hospitalOperations";

interface CrowdQueueResult {
  processed_video?: string;
  progress?: {
    phase?: string;
    percent?: number;
    processed_frames?: number;
    total_frames?: number;
  };
  progress_percent?: number;
  processed_frames?: number;
  total_frames?: number;
  live_frame_url?: string;
  video_information?: {
    width?: number;
    height?: number;
    fps?: number;
    processed_frames?: number;
    duration_seconds?: number;
  };
  crowd_statistics?: {
    peak_people?: number;
    final_people?: number;
  };
  queue_statistics?: {
    peak_waiting?: number;
    final_waiting?: number;
    minimum_stationary_seconds?: number;
  };
  congestion?: {
    current_level?: string;
    level_frame_counts?: Record<string, number>;
    thresholds?: Record<string, unknown>;
  };
  tracking?: {
    tracker?: string;
    person_id_format?: string;
    confidence_threshold?: number;
  };
}

const terminalStatuses = ["completed", "failed"];

function getResult(record: HospitalOperationsAnalysis): CrowdQueueResult {
  return (record.result || {}) as CrowdQueueResult;
}

function getVideoUrl(path: string | undefined, originalVideo: string): string {
  if (!path) return "";

  try {
    return new URL(path, originalVideo || window.location.origin).toString();
  } catch {
    return path;
  }
}

export default function CrowdQueuePage() {
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState("");
  const [uploading, setUploading] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [error, setError] = useState("");

  const [record, setRecord] =
    useState<HospitalOperationsAnalysis | null>(null);

  const [history, setHistory] =
    useState<HospitalOperationsAnalysis[]>([]);

  const [liveFrameUrl, setLiveFrameUrl] = useState("");

  const liveFrameRef = useRef("");
  const frameBusyRef = useRef(false);

  // ------------------------------------------------------
  // VIDEO PREVIEW
  // ------------------------------------------------------

  useEffect(() => {
    if (!file) {
      setPreview("");
      return;
    }

    const url = URL.createObjectURL(file);
    setPreview(url);

    return () => URL.revokeObjectURL(url);
  }, [file]);

  // ------------------------------------------------------
  // LIVE FRAME URL CLEANUP
  // ------------------------------------------------------

  useEffect(() => {
    return () => {
      if (liveFrameRef.current) {
        URL.revokeObjectURL(liveFrameRef.current);
      }
    };
  }, []);

  useEffect(() => {
    if (liveFrameRef.current) {
      URL.revokeObjectURL(liveFrameRef.current);
      liveFrameRef.current = "";
    }

    setLiveFrameUrl("");
  }, [record?.id]);

  // ------------------------------------------------------
  // LOAD ANALYSIS HISTORY
  // ------------------------------------------------------

  const loadHistory = useCallback(async () => {
    try {
      setLoadingHistory(true);

      const records = await getHospitalOperationsAnalyses();

      const crowdRecords = records.filter(
        (item) => item.feature === "crowd_queue"
      );

      setHistory(crowdRecords);

      setRecord((current) => {
        if (!current) return current;

        return (
          crowdRecords.find((item) => item.id === current.id) || current
        );
      });
    } catch {
      setError(
        "Unable to load analysis history. Check the backend connection."
      );
    } finally {
      setLoadingHistory(false);
    }
  }, []);

  useEffect(() => {
    void loadHistory();
  }, [loadHistory]);

  // ------------------------------------------------------
  // AUTOMATIC STATUS AND PROGRESS REFRESH
  // ------------------------------------------------------

  useEffect(() => {
    if (
      !record ||
      terminalStatuses.includes(record.status.toLowerCase())
    ) {
      return;
    }

    const interval = window.setInterval(() => {
      void loadHistory();
    }, 1000);

    return () => window.clearInterval(interval);
  }, [record?.id, record?.status, loadHistory]);

  // ------------------------------------------------------
  // LIVE ANNOTATED FRAME REFRESH
  // ------------------------------------------------------

  useEffect(() => {
    if (!record || record.status.toLowerCase() !== "processing") {
      return;
    }

    let active = true;

    const updateFrame = async () => {
      if (frameBusyRef.current) return;

      frameBusyRef.current = true;

      try {
        const blob = await getCrowdQueueLiveFrame(record.id);

        if (!active) return;

        const nextUrl = URL.createObjectURL(blob);

        if (liveFrameRef.current) {
          URL.revokeObjectURL(liveFrameRef.current);
        }

        liveFrameRef.current = nextUrl;
        setLiveFrameUrl(nextUrl);
      } catch {
        // The first frame may not exist immediately.
        // Retry automatically on the next refresh.
      } finally {
        frameBusyRef.current = false;
      }
    };

    void updateFrame();

    const interval = window.setInterval(() => {
      void updateFrame();
    }, 500);

    return () => {
      active = false;
      window.clearInterval(interval);
    };
  }, [record?.id, record?.status]);

  // ------------------------------------------------------
  // FILE VALIDATION
  // ------------------------------------------------------

  const handleFileChange = (selectedFile?: File) => {
    if (!selectedFile) return;

    const allowedExtensions = [
      ".mp4",
      ".mov",
      ".avi",
      ".mkv",
      ".webm",
    ];

    const extension = selectedFile.name
      .slice(selectedFile.name.lastIndexOf("."))
      .toLowerCase();

    if (!allowedExtensions.includes(extension)) {
      setError("Select an MP4, MOV, AVI, MKV, or WEBM video.");
      return;
    }

    if (selectedFile.size > 500 * 1024 * 1024) {
      setError("Video size cannot exceed 500 MB.");
      return;
    }

    setFile(selectedFile);
    setRecord(null);
    setError("");
  };

  // ------------------------------------------------------
  // UPLOAD VIDEO
  // ------------------------------------------------------

  const handleUpload = async () => {
    if (!file) {
      setError("Please select a hospital video first.");
      return;
    }

    try {
      setUploading(true);
      setError("");

      const response = await uploadCrowdQueueVideo(file);

      setRecord(response);
      setFile(null);

      await loadHistory();
    } catch (err: unknown) {
      const responseData =
        typeof err === "object" &&
        err !== null &&
        "response" in err &&
        typeof err.response === "object" &&
        err.response !== null &&
        "data" in err.response
          ? err.response.data
          : null;

      const message =
        typeof responseData === "object" &&
        responseData !== null &&
        "video" in responseData &&
        Array.isArray(responseData.video)
          ? String(responseData.video[0])
          : typeof responseData === "object" &&
              responseData !== null &&
              "detail" in responseData
            ? String(responseData.detail)
            : "Video upload failed. Check the Django backend.";

      setError(message);
    } finally {
      setUploading(false);
    }
  };

  const resetUpload = () => {
    setFile(null);
    setRecord(null);
    setError("");
  };

  const formatDate = (value: string) =>
    new Date(value).toLocaleString();

  // ------------------------------------------------------
  // RESULT DATA
  // ------------------------------------------------------

  const result = record ? getResult(record) : null;

  const processedVideo = record
    ? getVideoUrl(result?.processed_video, record.video)
    : "";

  const congestionLevel =
    result?.congestion?.current_level || "UNKNOWN";

  const isCompleted = record?.status.toLowerCase() === "completed";
  const isFailed = record?.status.toLowerCase() === "failed";
  const isProcessing = record?.status.toLowerCase() === "processing";
  const isQueued = record?.status.toLowerCase() === "queued";

  const progressPercent = Math.min(
    100,
    Math.max(
      0,
      result?.progress?.percent ??
        result?.progress_percent ??
        0
    )
  );

  const processedFrames =
    result?.progress?.processed_frames ??
    result?.processed_frames ??
    result?.video_information?.processed_frames ??
    0;

  const totalFrames =
    result?.progress?.total_frames ??
    result?.total_frames ??
    0;

  const statusColor = isCompleted
    ? "#32d69a"
    : isFailed
      ? "#ff8290"
      : "#ffb454";

  const liveStatsAvailable =
    Boolean(result?.crowd_statistics) ||
    Boolean(result?.queue_statistics);

  return (
    <div style={styles.page}>
      {/* HEADER */}
      <header style={styles.header}>
        <div>
          <div style={styles.eyebrow}>
            MEDIVISION AI / HOSPITAL OPERATIONS
          </div>

          <h1 style={styles.title}>Crowd & Queue Management</h1>

          <p style={styles.subtitle}>
            Monitor people movement, identify waiting individuals, and
            measure crowd congestion in hospital areas.
          </p>
        </div>

        <div style={styles.modelBadge}>
          <Activity size={17} />
          YOLO26 Person Detection
        </div>
      </header>

      {/* FEATURE CARDS */}
      <div style={styles.infoGrid}>
        <div style={styles.infoCard}>
          <Users size={23} color="#69a5ff" />
          <div>
            <strong>Unique Person IDs</strong>
            <span>Track individual people across video frames.</span>
          </div>
        </div>

        <div style={styles.infoCard}>
          <Video size={23} color="#32d69a" />
          <div>
            <strong>Video-Based Monitoring</strong>
            <span>Process uploaded hospital CCTV recordings.</span>
          </div>
        </div>

        <div style={styles.infoCard}>
          <Activity size={23} color="#ffb454" />
          <div>
            <strong>Congestion Analysis</strong>
            <span>Measure people inside the defined monitoring area.</span>
          </div>
        </div>
      </div>

      {/* UPLOAD AND STATUS */}
      <div style={styles.workspace}>
        <section style={styles.panel}>
          <div style={styles.panelHeading}>
            <FileVideo size={20} color="#69a5ff" />
            <h2>Upload Hospital Video</h2>
          </div>

          <label style={styles.uploadArea}>
            {preview ? (
              <video src={preview} controls style={styles.preview} />
            ) : (
              <>
                <Upload size={40} color="#69a5ff" />
                <strong>Select a hospital CCTV video</strong>
                <span>Click to browse MP4, MOV, AVI, MKV or WEBM</span>
                <span>Maximum file size: 500 MB</span>
              </>
            )}

            <input
              type="file"
              accept="video/mp4,video/quicktime,video/x-msvideo,video/x-matroska,video/webm,.mp4,.mov,.avi,.mkv,.webm"
              hidden
              onChange={(event) =>
                handleFileChange(event.target.files?.[0])
              }
            />
          </label>

          {file && (
            <div style={styles.fileInfo}>
              <FileVideo size={17} />
              <span>{file.name}</span>

              <button onClick={resetUpload} style={styles.resetButton}>
                Remove
              </button>
            </div>
          )}

          {error && (
            <div style={styles.error}>
              <AlertCircle size={17} />
              <span>{error}</span>
            </div>
          )}

          <button
            onClick={handleUpload}
            disabled={!file || uploading}
            style={{
              ...styles.uploadButton,
              opacity: !file || uploading ? 0.5 : 1,
            }}
          >
            {uploading ? (
              <>
                <RefreshCw size={18} />
                Uploading video...
              </>
            ) : (
              <>
                <Upload size={18} />
                Upload & Analyze Video
              </>
            )}
          </button>

          <p style={styles.uploadNote}>
            Uploaded videos enter the processing queue. Keep the Django
            video worker running to process new uploads.
          </p>
        </section>

        {/* ANALYSIS STATUS */}
        <section style={styles.panel}>
          <div style={styles.panelHeading}>
            <Activity size={20} color="#69a5ff" />
            <h2>Analysis Status</h2>
          </div>

          {!record && (
            <div style={styles.empty}>
              <FileVideo size={43} color="#526784" />
              <strong>Awaiting Video Upload</strong>
              <span>
                Select and upload a hospital video to begin AI analysis.
              </span>
            </div>
          )}

          {record && (
            <div style={styles.recordCard}>
              {isCompleted ? (
                <CheckCircle2 size={34} color="#32d69a" />
              ) : isFailed ? (
                <AlertCircle size={34} color="#ff8290" />
              ) : (
                <RefreshCw size={32} color="#ffb454" />
              )}

              <span style={styles.resultLabel}>ANALYSIS #{record.id}</span>

              <h3 style={styles.recordTitle}>
                {isCompleted
                  ? "AI Analysis Completed"
                  : isFailed
                    ? "Analysis Failed"
                    : "AI Video Processing"}
              </h3>

              <div style={styles.statusPill}>
                <span
                  style={{
                    ...styles.statusDot,
                    background: statusColor,
                  }}
                />
                <strong style={{ color: statusColor }}>
                  {record.status.toUpperCase()}
                </strong>
              </div>

              <div style={styles.recordDetails}>
                <div>
                  <span>Feature</span>
                  <strong>{record.feature_display}</strong>
                </div>

                <div>
                  <span>Created</span>
                  <strong>{formatDate(record.created_at)}</strong>
                </div>
              </div>

              {isProcessing && (
                <div style={styles.progressSection}>
                  <div style={styles.progressHeader}>
                    <strong>AI Processing Progress</strong>
                    <strong>{progressPercent.toFixed(0)}%</strong>
                  </div>

                  <div style={styles.progressTrack}>
                    <div
                      style={{
                        ...styles.progressFill,
                        width: `${progressPercent}%`,
                      }}
                    />
                  </div>

                  <span style={styles.progressText}>
                    {result?.progress?.phase ||
                      "Detecting and tracking people"}
                  </span>

                  <span style={styles.progressText}>
                    Frames: {processedFrames}
                    {totalFrames > 0 ? ` / ${totalFrames}` : ""}
                  </span>
                </div>
              )}

              {!isCompleted && !isFailed && (
                <div style={styles.pendingNotice}>
                  <Clock3 size={18} color="#ffb454" />
                  {isQueued
                    ? "Your video is waiting in the processing queue."
                    : "Your uploaded video is being analyzed. Live frames and statistics refresh automatically."}
                </div>
              )}

              {isFailed && (
                <div style={styles.errorNotice}>
                  <AlertCircle size={18} />
                  {record.error_message || "Video processing failed."}
                </div>
              )}

              <button onClick={resetUpload} style={styles.newButton}>
                <RefreshCw size={16} />
                Upload Another Video
              </button>
            </div>
          )}
        </section>
      </div>

      {/* LIVE VIDEO */}
      {isProcessing && (
        <section style={styles.panel}>
          <div style={styles.panelHeading}>
            <Video size={20} color="#32d69a" />
            <h2>Live AI Tracking</h2>
            <span style={styles.liveBadge}>LIVE</span>
          </div>

          {liveFrameUrl ? (
            <img
              src={liveFrameUrl}
              alt="Latest annotated frame from uploaded hospital video"
              style={styles.liveFrame}
            />
          ) : (
            <div style={styles.livePlaceholder}>
              <RefreshCw size={30} color="#69a5ff" />
              <strong>Waiting for the first annotated frame...</strong>
              <span>
                The AI worker will display tracking results here.
              </span>
            </div>
          )}

          <p style={styles.uploadNote}>
            Live preview is generated from the uploaded video. It does not
            access a webcam or hospital camera.
          </p>
        </section>
      )}

      {/* AI STATISTICS */}
      {record && (isProcessing || isCompleted) && (
        <section style={styles.panel}>
          <div style={styles.panelHeading}>
            <Activity size={20} color="#32d69a" />
            <h2>
              {isCompleted ? "AI Analysis Results" : "Live AI Statistics"}
            </h2>
          </div>

          <div style={styles.statsGrid}>
            <div style={styles.statCard}>
              <Users size={23} color="#69a5ff" />
              <span>Peak Crowd</span>
              <strong>
                {result?.crowd_statistics?.peak_people ?? 0}
              </strong>
              <small>Maximum people inside the marked area</small>
            </div>

            <div style={styles.statCard}>
              <Users size={23} color="#32d69a" />
              <span>Current Crowd</span>
              <strong>
                {result?.crowd_statistics?.final_people ?? 0}
              </strong>
              <small>People inside the area</small>
            </div>

            <div style={styles.statCard}>
              <Clock3 size={23} color="#ffb454" />
              <span>Peak Queue</span>
              <strong>
                {result?.queue_statistics?.peak_waiting ?? 0}
              </strong>
              <small>Maximum stationary waiting people</small>
            </div>

            <div style={styles.statCard}>
              <Activity size={23} color="#c49aff" />
              <span>Current Queue</span>
              <strong>
                {result?.queue_statistics?.final_waiting ?? 0}
              </strong>
              <small>Stationary waiting people</small>
            </div>
          </div>

          {liveStatsAvailable && (
            <div style={styles.congestionCard}>
              <div>
                <span style={styles.metricLabel}>
                  {isCompleted ? "FINAL" : "CURRENT"} CONGESTION LEVEL
                </span>

                <strong
                  style={{
                    ...styles.congestionValue,
                    color:
                      congestionLevel === "CRITICAL"
                        ? "#ff5c70"
                        : congestionLevel === "HIGH"
                          ? "#ff9b55"
                          : congestionLevel === "MODERATE"
                            ? "#ffcc66"
                            : "#32d69a",
                  }}
                >
                  {congestionLevel}
                </strong>
              </div>

              <div style={styles.videoMeta}>
                <span>
                  Resolution: {result?.video_information?.width ?? "—"} ×{" "}
                  {result?.video_information?.height ?? "—"}
                </span>

                <span>
                  FPS: {result?.video_information?.fps ?? "—"}
                </span>

                <span>
                  Frames processed: {processedFrames}
                </span>

                <span>
                  Duration:{" "}
                  {result?.video_information?.duration_seconds ?? "—"} sec
                </span>
              </div>
            </div>
          )}
        </section>
      )}

      {/* PROCESSED VIDEO */}
      {isCompleted && result && (
        <section style={styles.panel}>
          <div style={styles.panelHeading}>
            <Video size={20} color="#69a5ff" />
            <h2>Processed AI Video</h2>
          </div>

          {processedVideo ? (
            <video
              key={processedVideo}
              src={processedVideo}
              controls
              preload="metadata"
              style={styles.processedVideo}
            />
          ) : (
            <div style={styles.historyEmpty}>
              Processed video URL is not available in the analysis result.
            </div>
          )}

          <p style={styles.uploadNote}>
            The annotated video displays tracked people, person IDs,
            bounding boxes, queue boundary, crowd count, and congestion.
          </p>
        </section>
      )}

      {/* HISTORY */}
      <section style={styles.panel}>
        <div style={styles.historyHeader}>
          <div style={styles.panelHeading}>
            <Clock3 size={20} color="#69a5ff" />
            <h2>Recent Video Analyses</h2>
          </div>

          <button
            onClick={() => void loadHistory()}
            disabled={loadingHistory}
            style={styles.refreshButton}
          >
            <RefreshCw size={15} />
            Refresh
          </button>
        </div>

        {loadingHistory ? (
          <div style={styles.historyEmpty}>Loading analysis history...</div>
        ) : history.length === 0 ? (
          <div style={styles.historyEmpty}>
            No crowd and queue videos uploaded yet.
          </div>
        ) : (
          <div style={styles.historyList}>
            {history.map((item) => (
              <button
                key={item.id}
                onClick={() => setRecord(item)}
                style={styles.historyItem}
              >
                <div style={styles.historyIcon}>
                  <FileVideo size={19} color="#69a5ff" />
                </div>

                <div style={styles.historyDetails}>
                  <strong>Analysis #{item.id}</strong>
                  <span>{formatDate(item.created_at)}</span>
                </div>

                <span
                  style={{
                    ...styles.status,
                    color:
                      item.status === "completed"
                        ? "#32d69a"
                        : item.status === "failed"
                          ? "#ff8290"
                          : "#ffb454",
                  }}
                >
                  {item.status.toUpperCase()}
                </span>
              </button>
            ))}
          </div>
        )}
      </section>

      <div style={styles.disclaimer}>
        <ShieldAlert size={19} color="#ffb454" />
        <span>
          AI-generated tracking and congestion results are intended for
          operational monitoring and require human verification. Congestion
          thresholds are initial demonstration settings, not validated
          hospital safety limits.
        </span>
      </div>
    </div>
  );
}

// --------------------------------------------------------
// PAGE STYLES
// --------------------------------------------------------

const styles: Record<string, CSSProperties> = {
  page: {
    color: "#edf4ff",
    padding: "30px",
    maxWidth: "1450px",
    margin: "0 auto",
  },
  header: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    flexWrap: "wrap",
    gap: 20,
    marginBottom: 28,
  },
  eyebrow: {
    color: "#69a5ff",
    fontSize: 11,
    letterSpacing: 2,
    marginBottom: 12,
  },
  title: {
    fontSize: "clamp(25px, 3vw, 34px)",
    margin: 0,
    fontWeight: 700,
  },
  subtitle: {
    color: "#91a2bd",
    marginTop: 10,
    maxWidth: 720,
    lineHeight: 1.6,
  },
  modelBadge: {
    display: "flex",
    alignItems: "center",
    gap: 9,
    padding: "12px 17px",
    border: "1px solid rgba(105,165,255,.25)",
    borderRadius: 12,
    color: "#69a5ff",
    background: "rgba(40,90,160,.12)",
  },
  infoGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit,minmax(220px,1fr))",
    gap: 16,
    marginBottom: 22,
  },
  infoCard: {
    display: "flex",
    alignItems: "center",
    gap: 14,
    padding: 19,
    borderRadius: 14,
    border: "1px solid rgba(132,165,220,.13)",
    background: "rgba(15,27,49,.75)",
  },
  workspace: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit,minmax(min(100%,350px),1fr))",
    gap: 20,
  },
  panel: {
    padding: 23,
    minWidth: 0,
    borderRadius: 16,
    border: "1px solid rgba(132,165,220,.13)",
    background: "rgba(15,27,49,.78)",
    marginBottom: 20,
  },
  panelHeading: {
    display: "flex",
    alignItems: "center",
    gap: 11,
    marginBottom: 22,
  },
  uploadArea: {
    minHeight: 290,
    border: "1px dashed rgba(105,165,255,.4)",
    borderRadius: 13,
    background: "rgba(6,16,34,.55)",
    display: "flex",
    flexDirection: "column",
    alignItems: "center",
    justifyContent: "center",
    gap: 13,
    cursor: "pointer",
    padding: 15,
    textAlign: "center",
    color: "#edf4ff",
  },
  preview: {
    width: "100%",
    maxHeight: 270,
    objectFit: "contain",
    borderRadius: 8,
  },
  fileInfo: {
    display: "flex",
    alignItems: "center",
    gap: 9,
    padding: 12,
    marginTop: 12,
    background: "rgba(105,165,255,.08)",
    borderRadius: 9,
    fontSize: 12,
    overflow: "hidden",
  },
  resetButton: {
    marginLeft: "auto",
    color: "#ff8290",
    background: "transparent",
    border: 0,
    cursor: "pointer",
  },
  uploadButton: {
    width: "100%",
    marginTop: 18,
    padding: 15,
    borderRadius: 10,
    border: 0,
    color: "white",
    background: "linear-gradient(110deg,#287bff,#7659ef)",
    fontSize: 14,
    fontWeight: 600,
    display: "flex",
    justifyContent: "center",
    alignItems: "center",
    gap: 10,
    cursor: "pointer",
  },
  uploadNote: {
    color: "#91a2bd",
    fontSize: 11,
    lineHeight: 1.6,
    marginTop: 13,
  },
  empty: {
    minHeight: 350,
    display: "flex",
    flexDirection: "column",
    alignItems: "center",
    justifyContent: "center",
    gap: 14,
    textAlign: "center",
    color: "#91a2bd",
    padding: 20,
  },
  recordCard: {
    minHeight: 350,
    display: "flex",
    flexDirection: "column",
    alignItems: "center",
    justifyContent: "center",
    gap: 12,
    textAlign: "center",
    padding: 15,
  },
  resultLabel: {
    fontSize: 10,
    color: "#91a2bd",
    letterSpacing: 2,
  },
  recordTitle: {
    fontSize: 20,
    margin: 0,
  },
  statusPill: {
    display: "flex",
    alignItems: "center",
    gap: 8,
    padding: "7px 12px",
    borderRadius: 20,
    background: "rgba(255,255,255,.04)",
    fontSize: 11,
    letterSpacing: 1,
  },
  statusDot: {
    width: 8,
    height: 8,
    borderRadius: "50%",
  },
  recordDetails: {
    display: "grid",
    gridTemplateColumns: "repeat(2,minmax(0,1fr))",
    gap: 15,
    width: "100%",
    textAlign: "left",
    marginTop: 12,
  },
  pendingNotice: {
    display: "flex",
    alignItems: "flex-start",
    gap: 10,
    textAlign: "left",
    padding: 13,
    borderRadius: 10,
    background: "rgba(255,180,84,.07)",
    color: "#c3cde0",
    fontSize: 11,
    lineHeight: 1.6,
    marginTop: 8,
  },
  errorNotice: {
    display: "flex",
    alignItems: "flex-start",
    gap: 10,
    textAlign: "left",
    padding: 13,
    borderRadius: 10,
    background: "rgba(255,100,120,.08)",
    color: "#ff8290",
    fontSize: 11,
    lineHeight: 1.6,
    marginTop: 8,
  },
  newButton: {
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    gap: 8,
    width: "100%",
    marginTop: 10,
    padding: 12,
    borderRadius: 9,
    border: "1px solid rgba(105,165,255,.3)",
    color: "#69a5ff",
    background: "transparent",
    cursor: "pointer",
  },
  error: {
    display: "flex",
    gap: 9,
    alignItems: "center",
    color: "#ff8290",
    fontSize: 12,
    marginTop: 12,
  },
  progressSection: {
    width: "100%",
    textAlign: "left",
    marginTop: 12,
  },
  progressHeader: {
    display: "flex",
    justifyContent: "space-between",
    fontSize: 12,
    marginBottom: 9,
  },
  progressTrack: {
    width: "100%",
    height: 8,
    borderRadius: 20,
    background: "rgba(255,255,255,.09)",
    overflow: "hidden",
  },
  progressFill: {
    height: "100%",
    borderRadius: 20,
    background: "linear-gradient(90deg,#287bff,#32d69a)",
    transition: "width .3s ease",
  },
  progressText: {
    display: "block",
    color: "#91a2bd",
    fontSize: 11,
    marginTop: 8,
  },
  liveBadge: {
    fontSize: 10,
    letterSpacing: 1,
    color: "#32d69a",
    border: "1px solid rgba(50,214,154,.35)",
    borderRadius: 20,
    padding: "5px 9px",
    marginLeft: "auto",
  },
  liveFrame: {
    width: "100%",
    maxHeight: 620,
    objectFit: "contain",
    background: "#000",
    borderRadius: 12,
    display: "block",
  },
  livePlaceholder: {
    minHeight: 300,
    display: "flex",
    flexDirection: "column",
    alignItems: "center",
    justifyContent: "center",
    gap: 14,
    color: "#91a2bd",
    background: "rgba(6,16,34,.55)",
    borderRadius: 12,
    textAlign: "center",
  },
  statsGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit,minmax(190px,1fr))",
    gap: 14,
  },
  statCard: {
    display: "flex",
    flexDirection: "column",
    gap: 9,
    padding: 19,
    borderRadius: 12,
    border: "1px solid rgba(132,165,220,.13)",
    background: "rgba(6,16,34,.55)",
  },
  congestionCard: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    flexWrap: "wrap",
    gap: 20,
    marginTop: 20,
    padding: 19,
    borderRadius: 12,
    background: "rgba(6,16,34,.55)",
    border: "1px solid rgba(132,165,220,.13)",
  },
  metricLabel: {
    display: "block",
    color: "#91a2bd",
    fontSize: 10,
    letterSpacing: 1.5,
    marginBottom: 8,
  },
  congestionValue: {
    fontSize: 27,
  },
  videoMeta: {
    display: "flex",
    flexDirection: "column",
    gap: 6,
    color: "#91a2bd",
    fontSize: 11,
  },
  processedVideo: {
    width: "100%",
    maxHeight: 620,
    background: "#000",
    borderRadius: 12,
  },
  historyHeader: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    flexWrap: "wrap",
    gap: 10,
  },
  refreshButton: {
    display: "flex",
    alignItems: "center",
    gap: 7,
    padding: "9px 13px",
    borderRadius: 8,
    border: "1px solid rgba(105,165,255,.25)",
    color: "#69a5ff",
    background: "transparent",
    cursor: "pointer",
  },
  historyEmpty: {
    color: "#91a2bd",
    textAlign: "center",
    padding: 30,
    fontSize: 13,
  },
  historyList: {
    display: "flex",
    flexDirection: "column",
    gap: 10,
  },
  historyItem: {
    display: "flex",
    alignItems: "center",
    gap: 13,
    width: "100%",
    padding: 13,
    borderRadius: 10,
    background: "rgba(6,16,34,.55)",
    border: "1px solid rgba(132,165,220,.1)",
    color: "#edf4ff",
    textAlign: "left",
    cursor: "pointer",
  },
  historyIcon: {
    width: 38,
    height: 38,
    display: "grid",
    placeItems: "center",
    borderRadius: 9,
    background: "rgba(105,165,255,.1)",
  },
  historyDetails: {
    display: "flex",
    flexDirection: "column",
    gap: 5,
    minWidth: 0,
    flex: 1,
    fontSize: 12,
  },
  status: {
    fontSize: 10,
    letterSpacing: 1,
    border: "1px solid rgba(132,165,220,.2)",
    borderRadius: 6,
    padding: "6px 9px",
  },
  disclaimer: {
    display: "flex",
    alignItems: "center",
    gap: 12,
    padding: 17,
    marginTop: 2,
    borderRadius: 12,
    background: "rgba(255,180,84,.07)",
    border: "1px solid rgba(255,180,84,.15)",
    color: "#c3cde0",
    fontSize: 12,
    lineHeight: 1.6,
  },
};
