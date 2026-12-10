import { useEffect, useState } from "react";
import type { CSSProperties } from "react";
import {
  Activity,
  AlertCircle,
  CheckCircle2,
  FileImage,
  Loader2,
  ScanLine,
  ShieldAlert,
  Upload,
  X,
} from "lucide-react";
import api from "../../api/client";

interface Detection {
  class_id: number;
  class_name: string;
  confidence: number;
  bounding_box: {
    x1: number;
    y1: number;
    x2: number;
    y2: number;
  };
}

interface AnalysisResult {
  fracture_detected: boolean;
  total_detections: number;
  detections: Detection[];
  annotated_image_url?: string;
  model?: string;
  confidence_threshold?: number;
  disclaimer?: string;
}

const BoneFracturePage = () => {
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState("");
  const [resultImage, setResultImage] = useState("");
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    return () => {
      if (preview) URL.revokeObjectURL(preview);
    };
  }, [preview]);

  const handleFile = (selectedFile?: File) => {
    if (!selectedFile) return;

    if (!["image/jpeg", "image/png"].includes(selectedFile.type)) {
      setError("Please upload a JPG or PNG image.");
      return;
    }

    if (selectedFile.size > 20 * 1024 * 1024) {
      setError("Image size must be less than 20 MB.");
      return;
    }

    setFile(selectedFile);
    setPreview(URL.createObjectURL(selectedFile));
    setResult(null);
    setResultImage("");
    setError("");
  };

  const handleAnalyze = async () => {
    if (!file) {
      setError("Please upload an X-ray image first.");
      return;
    }

    setLoading(true);
    setError("");
    setResult(null);
    setResultImage("");

    try {
      const formData = new FormData();
      formData.append("image", file);

      const response = await api.post(
        "medical-imaging/bone-fracture/detect/",
        formData
      );

      const analysis = response.data?.analysis ?? response.data;
      const prediction = analysis?.result;

      if (!prediction) {
        throw new Error("The server returned an unexpected response.");
      }

      setResult(prediction);

      if (prediction.annotated_image_url) {
        const imageUrl = prediction.annotated_image_url;

        setResultImage(
          imageUrl.startsWith("http")
            ? imageUrl
            : `http://127.0.0.1:8000${imageUrl.startsWith("/") ? "" : "/"}${imageUrl}`
        );
      }
    } catch (err: any) {
      const message =
        err.response?.data?.error ||
        err.response?.data?.detail ||
        err.response?.data?.message ||
        err.message ||
        "Unable to analyze this image.";

      setError(message);
    } finally {
      setLoading(false);
    }
  };

  const styles: Record<string, CSSProperties> = {
    page: {
      padding: "28px",
      color: "#e5e7eb",
      minHeight: "100%",
    },
    heading: {
      fontSize: "27px",
      fontWeight: 700,
      marginBottom: "8px",
      color: "#f8fafc",
    },
    subtitle: {
      color: "#94a3b8",
      marginBottom: "28px",
      fontSize: "14px",
    },
    grid: {
      display: "grid",
      gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 340px), 1fr))",
      gap: "22px",
      alignItems: "start",
    },
    panel: {
      background: "rgba(15, 23, 42, 0.72)",
      border: "1px solid rgba(148, 163, 184, 0.16)",
      borderRadius: "16px",
      padding: "22px",
      minWidth: 0,
    },
    panelTitle: {
      fontSize: "16px",
      fontWeight: 650,
      marginBottom: "18px",
      color: "#f1f5f9",
      display: "flex",
      alignItems: "center",
      gap: "9px",
    },
    upload: {
      border: "1px dashed rgba(96, 165, 250, 0.45)",
      background: "rgba(30, 41, 59, 0.45)",
      borderRadius: "13px",
      minHeight: "210px",
      display: "flex",
      flexDirection: "column",
      alignItems: "center",
      justifyContent: "center",
      textAlign: "center",
      padding: "20px",
      cursor: "pointer",
      color: "#94a3b8",
    },
    image: {
      width: "100%",
      maxHeight: "390px",
      objectFit: "contain",
      borderRadius: "10px",
      background: "#020617",
    },
    button: {
      width: "100%",
      marginTop: "18px",
      padding: "13px",
      border: "none",
      borderRadius: "10px",
      background: loading ? "#334155" : "#2563eb",
      color: "white",
      fontWeight: 650,
      cursor: loading ? "not-allowed" : "pointer",
      display: "flex",
      alignItems: "center",
      justifyContent: "center",
      gap: "9px",
    },
    muted: {
      color: "#94a3b8",
      fontSize: "13px",
      lineHeight: 1.6,
    },
    metric: {
      background: "rgba(30, 41, 59, 0.65)",
      border: "1px solid rgba(148, 163, 184, 0.12)",
      padding: "15px",
      borderRadius: "11px",
      marginBottom: "12px",
    },
  };

  return (
    <div style={styles.page}>
      <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
        <div
          style={{
            background: "rgba(59, 130, 246, 0.15)",
            padding: "12px",
            borderRadius: "12px",
            color: "#60a5fa",
          }}
        >
          <ScanLine size={25} />
        </div>

        <div>
          <h1 style={styles.heading}>Bone Fracture Detection</h1>
          <p style={{ ...styles.muted, margin: 0 }}>
            AI-assisted X-ray fracture detection
          </p>
        </div>
      </div>

      <p style={styles.subtitle}>
        Upload an X-ray image to analyze it using the integrated YOLO model.
      </p>

      <div style={styles.grid}>
        <section style={styles.panel}>
          <h2 style={styles.panelTitle}>
            <Upload size={18} color="#60a5fa" />
            Upload X-ray Image
          </h2>

          {!preview ? (
            <label style={styles.upload}>
              <FileImage size={38} color="#60a5fa" />
              <p style={{ color: "#e2e8f0", fontWeight: 600 }}>
                Click to upload X-ray
              </p>
              <span style={styles.muted}>JPG or PNG · Maximum 20 MB</span>
              <input
                type="file"
                accept="image/jpeg,image/png"
                hidden
                onChange={(event) => handleFile(event.target.files?.[0])}
              />
            </label>
          ) : (
            <div>
              <img src={preview} alt="Uploaded X-ray" style={styles.image} />
              <button
                onClick={() => {
                  setPreview("");
                  setFile(null);
                  setResult(null);
                  setResultImage("");
                  setError("");
                }}
                style={{
                  marginTop: "12px",
                  background: "transparent",
                  border: "1px solid #475569",
                  borderRadius: "8px",
                  color: "#f87171",
                  padding: "8px 12px",
                  cursor: "pointer",
                  display: "flex",
                  alignItems: "center",
                  gap: "7px",
                }}
              >
                <X size={15} /> Remove image
              </button>
            </div>
          )}

          {error && (
            <div
              style={{
                marginTop: "15px",
                padding: "12px",
                borderRadius: "9px",
                background: "rgba(127, 29, 29, 0.2)",
                color: "#fca5a5",
                fontSize: "13px",
                display: "flex",
                gap: "8px",
              }}
            >
              <AlertCircle size={17} />
              {error}
            </div>
          )}

          <button
            style={{
              ...styles.button,
              opacity: !file || loading ? 0.6 : 1,
            }}
            disabled={!file || loading}
            onClick={handleAnalyze}
          >
            {loading ? (
              <>
                <Loader2 size={18} className="animate-spin" />
                Analyzing X-ray...
              </>
            ) : (
              <>
                <Activity size={18} />
                Analyze X-ray
              </>
            )}
          </button>

          <p style={{ ...styles.muted, marginTop: "14px" }}>
            The uploaded image is sent to your MediVision AI backend for
            processing.
          </p>
        </section>

        <section style={styles.panel}>
          <h2 style={styles.panelTitle}>
            <ScanLine size={18} color="#60a5fa" />
            Analysis Results
          </h2>

          {!result && !loading && (
            <div
              style={{
                minHeight: "230px",
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                justifyContent: "center",
                textAlign: "center",
                color: "#64748b",
              }}
            >
              <ShieldAlert size={42} />
              <p style={{ color: "#cbd5e1", fontWeight: 600 }}>
                Awaiting X-ray Analysis
              </p>
              <p style={styles.muted}>
                Upload an image and click Analyze X-ray to view the results.
              </p>
            </div>
          )}

          {loading && (
            <div
              style={{
                minHeight: "230px",
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                justifyContent: "center",
                gap: "14px",
                color: "#93c5fd",
              }}
            >
              <Loader2 size={38} className="animate-spin" />
              Processing image with YOLO...
            </div>
          )}

          {result && (
            <div>
              <div
                style={{
                  ...styles.metric,
                  borderColor: result.fracture_detected
                    ? "rgba(248, 113, 113, 0.4)"
                    : "rgba(74, 222, 128, 0.3)",
                }}
              >
                <div style={{ display: "flex", alignItems: "center", gap: 9 }}>
                  {result.fracture_detected ? (
                    <AlertCircle color="#f87171" size={20} />
                  ) : (
                    <CheckCircle2 color="#4ade80" size={20} />
                  )}
                  <strong>
                    {result.fracture_detected
                      ? "Potential Fracture Detected"
                      : "No Fracture Detected"}
                  </strong>
                </div>
                <p style={styles.muted}>
                  Model detections: {result.total_detections}
                </p>
              </div>

              {resultImage && (
                <div style={{ marginBottom: "18px" }}>
                  <p style={{ ...styles.muted, marginBottom: "9px" }}>
                    Annotated X-ray
                  </p>
                  <img
                    src={resultImage}
                    alt="AI annotated X-ray result"
                    style={styles.image}
                  />
                </div>
              )}

              <h3 style={{ fontSize: "14px", marginBottom: "12px" }}>
                Detection Details
              </h3>

              {result.detections.length === 0 ? (
                <p style={styles.muted}>
                  The model did not identify any fracture regions in this
                  image. This does not rule out a fracture.
                </p>
              ) : (
                result.detections.map((detection, index) => (
                  <div key={index} style={styles.metric}>
                    <strong>
                      {detection.class_name} #{index + 1}
                    </strong>
                    <p style={styles.muted}>
                      Confidence: {(detection.confidence * 100).toFixed(2)}%
                    </p>
                    <p style={styles.muted}>
                      Bounding box:{" "}
                      {[
                        detection.bounding_box.x1,
                        detection.bounding_box.y1,
                        detection.bounding_box.x2,
                        detection.bounding_box.y2,
                      ].join(", ")}
                    </p>
                  </div>
                ))
              )}

              <p style={styles.muted}>
                Model: {result.model || "YOLO Bone Fracture Detection"}
              </p>

              <div
                style={{
                  marginTop: "16px",
                  padding: "13px",
                  borderRadius: "9px",
                  background: "rgba(245, 158, 11, 0.08)",
                  color: "#fbbf24",
                  fontSize: "12px",
                  lineHeight: 1.6,
                }}
              >
                {result.disclaimer ||
                  "AI-assisted research output only. Not a medical diagnosis. Clinical interpretation by a qualified radiologist is required."}
              </div>
            </div>
          )}
        </section>
      </div>
    </div>
  );
};

export default BoneFracturePage;
