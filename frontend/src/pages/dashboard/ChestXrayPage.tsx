
import { useEffect, useState } from "react";
import {
  Activity,
  AlertCircle,
  CheckCircle2,
  FileImage,
  RefreshCw,
  ScanLine,
  ShieldAlert,
  Upload,
} from "lucide-react";

import {
  predictChestXray,
  type ChestXrayResult,
} from "../../api/medicalImaging";

export default function ChestXrayPage() {
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState("");
  const [result, setResult] = useState<ChestXrayResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!file) {
      setPreview("");
      return;
    }

    const url = URL.createObjectURL(file);
    setPreview(url);

    return () => URL.revokeObjectURL(url);
  }, [file]);

  const handleFileChange = (selectedFile?: File) => {
    if (!selectedFile) return;

    if (!["image/jpeg", "image/png", "image/tiff"].includes(selectedFile.type)) {
      setError("Please select a JPG, PNG, or TIFF image.");
      return;
    }

    if (selectedFile.size > 20 * 1024 * 1024) {
      setError("Image size must be below 20 MB.");
      return;
    }

    setFile(selectedFile);
    setResult(null);
    setError("");
  };

  const handleAnalyze = async () => {
    if (!file) {
      setError("Please upload a chest X-ray image first.");
      return;
    }

    try {
      setLoading(true);
      setError("");
      setResult(null);

      const response = await predictChestXray(file);
      setResult(response.analysis.result);
    } catch (err: unknown) {
      const message =
        typeof err === "object" &&
        err !== null &&
        "response" in err &&
        typeof err.response === "object" &&
        err.response !== null &&
        "data" in err.response &&
        typeof err.response.data === "object" &&
        err.response.data !== null &&
        "error" in err.response.data &&
        typeof err.response.data.error === "string"
          ? err.response.data.error
          : "Unable to analyze the image. Check that the backend is running.";

      setError(message);
    } finally {
      setLoading(false);
    }
  };

  const resetAnalysis = () => {
    setFile(null);
    setResult(null);
    setError("");
  };

  const colors: Record<string, string> = {
    NORMAL: "#32d69a",
    PNEUMONIA: "#ffb454",
    TUBERCULOSIS: "#ff7185",
  };

  return (
    <div style={styles.page}>
      <header style={styles.header}>
        <div>
          <div style={styles.eyebrow}>
            MEDIVISION AI / MEDICAL IMAGING
          </div>
          <h1 style={styles.title}>Chest X-ray Classification</h1>
          <p style={styles.subtitle}>
            AI-powered analysis of chest radiographs using ResNet50.
          </p>
        </div>

        <div style={styles.modelBadge}>
          <Activity size={16} />
          ResNet50 Model
        </div>
      </header>

      <div style={styles.infoGrid}>
        <div style={styles.infoCard}>
          <ScanLine size={21} color="#69a5ff" />
          <div>
            <strong>3-Class Classification</strong>
            <span>Normal, Pneumonia, Tuberculosis</span>
          </div>
        </div>

        <div style={styles.infoCard}>
          <Activity size={21} color="#32d69a" />
          <div>
            <strong>98.05% Test Accuracy</strong>
            <span>Evaluation on 1,951 test images</span>
          </div>
        </div>
      </div>

      <div style={styles.workspace}>
        <section style={styles.panel}>
          <div style={styles.panelHeading}>
            <FileImage size={19} color="#69a5ff" />
            <h2>Upload X-ray Image</h2>
          </div>

          <label style={styles.uploadArea}>
            {preview ? (
              <img
                src={preview}
                alt="Uploaded chest X-ray preview"
                style={styles.preview}
              />
            ) : (
              <>
                <Upload size={38} color="#69a5ff" />
                <strong>Choose a chest X-ray image</strong>
                <span>Click to browse JPG, PNG or TIFF files</span>
                <span>Maximum file size: 20 MB</span>
              </>
            )}

            <input
              type="file"
              accept=".jpg,.jpeg,.png,.tif,.tiff"
              hidden
              onChange={(event) =>
                handleFileChange(event.target.files?.[0])
              }
            />
          </label>

          {file && (
            <div style={styles.fileInfo}>
              <FileImage size={16} />
              <span>{file.name}</span>
              <button onClick={resetAnalysis} style={styles.resetButton}>
                Remove
              </button>
            </div>
          )}

          {error && (
            <div style={styles.error}>
              <AlertCircle size={17} />
              {error}
            </div>
          )}

          <button
            onClick={handleAnalyze}
            disabled={!file || loading}
            style={{
              ...styles.analyzeButton,
              opacity: !file || loading ? 0.5 : 1,
            }}
          >
            {loading ? (
              <>
                <RefreshCw size={18} />
                Analyzing image...
              </>
            ) : (
              <>
                <ScanLine size={18} />
                Analyze Chest X-ray
              </>
            )}
          </button>
        </section>

        <section style={styles.panel}>
          <div style={styles.panelHeading}>
            <Activity size={19} color="#69a5ff" />
            <h2>Analysis Results</h2>
          </div>

          {!result && !loading && (
            <div style={styles.empty}>
              <FileImage size={42} color="#526784" />
              <strong>Awaiting Analysis</strong>
              <span>
                Upload an X-ray and click Analyze to see the prediction.
              </span>
            </div>
          )}

          {loading && (
            <div style={styles.empty}>
              <RefreshCw size={36} color="#69a5ff" />
              <strong>Processing X-ray</strong>
              <span>Your image is being analyzed by the AI model.</span>
            </div>
          )}

          {result && (
            <div>
              <div style={styles.resultCard}>
                <CheckCircle2
                  size={24}
                  color={colors[result.prediction] || "#69a5ff"}
                />
                <span style={styles.resultLabel}>PREDICTED CLASS</span>
                <h2
                  style={{
                    ...styles.prediction,
                    color: colors[result.prediction] || "#69a5ff",
                  }}
                >
                  {result.prediction}
                </h2>
                <span style={styles.confidence}>
                  {result.confidence.toFixed(2)}% confidence
                </span>
              </div>

              <h3 style={styles.probabilityTitle}>
                Class Probabilities
              </h3>

              {Object.entries(result.probabilities).map(
                ([name, probability]) => (
                  <div key={name} style={styles.probabilityRow}>
                    <div style={styles.probabilityHeader}>
                      <span>{name}</span>
                      <strong>{probability.toFixed(2)}%</strong>
                    </div>

                    <div style={styles.progressTrack}>
                      <div
                        style={{
                          ...styles.progressBar,
                          width: `${probability}%`,
                          background: colors[name] || "#69a5ff",
                        }}
                      />
                    </div>
                  </div>
                )
              )}

              <div style={styles.modelInfo}>
                Model: {result.model} | Device: {result.device}
              </div>

              <button onClick={resetAnalysis} style={styles.newButton}>
                <RefreshCw size={16} />
                New Analysis
              </button>
            </div>
          )}
        </section>
      </div>

      <div style={styles.disclaimer}>
        <ShieldAlert size={18} color="#ffb454" />
        <span>
          Research prototype only. This AI prediction is not a medical
          diagnosis and must not replace professional radiologist review.
        </span>
      </div>
    </div>
  );
}

const styles: Record<string, React.CSSProperties> = {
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
    gridTemplateColumns: "repeat(auto-fit, minmax(230px, 1fr))",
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
  panel: {
    padding: 23,
    minWidth: 0,
    borderRadius: 16,
    border: "1px solid rgba(132,165,220,.13)",
    background: "rgba(15,27,49,.78)",
  },
  workspace: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 350px), 1fr))",
    gap: 20,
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
    maxWidth: "100%",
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
  },
  resetButton: {
    marginLeft: "auto",
    color: "#ff8290",
    background: "transparent",
    border: 0,
    cursor: "pointer",
  },
  analyzeButton: {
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
  resultCard: {
    padding: 24,
    textAlign: "center",
    borderRadius: 13,
    background: "rgba(7,17,36,.7)",
    border: "1px solid rgba(132,165,220,.13)",
    display: "flex",
    flexDirection: "column",
    alignItems: "center",
    gap: 10,
  },
  resultLabel: {
    fontSize: 10,
    color: "#91a2bd",
    letterSpacing: 2,
  },
  prediction: {
    fontSize: 31,
    margin: 0,
  },
  confidence: {
    color: "#edf4ff",
    fontSize: 14,
  },
  probabilityTitle: {
    fontSize: 14,
    marginTop: 25,
    marginBottom: 18,
  },
  probabilityRow: {
    marginBottom: 17,
  },
  probabilityHeader: {
    display: "flex",
    justifyContent: "space-between",
    fontSize: 12,
    marginBottom: 8,
  },
  progressTrack: {
    height: 7,
    borderRadius: 10,
    background: "#253550",
    overflow: "hidden",
  },
  progressBar: {
    height: "100%",
    borderRadius: 10,
  },
  modelInfo: {
    color: "#91a2bd",
    fontSize: 11,
    marginTop: 22,
  },
  newButton: {
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    gap: 8,
    width: "100%",
    marginTop: 18,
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
  disclaimer: {
    display: "flex",
    alignItems: "center",
    gap: 12,
    padding: 17,
    marginTop: 22,
    borderRadius: 12,
    background: "rgba(255,180,84,.07)",
    border: "1px solid rgba(255,180,84,.15)",
    color: "#c3cde0",
    fontSize: 12,
  },
};
