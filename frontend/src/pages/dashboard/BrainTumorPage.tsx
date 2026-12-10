
import { useState } from "react";
import {
  Brain,
  Upload,
  Scan,
  Activity,
  Image as ImageIcon,
  AlertCircle,
  CheckCircle2,
  Loader2,
  X,
} from "lucide-react";
import "./BrainTumorPage.css";

const API_URL =
  "http://127.0.0.1:8000/api/v1/medical-imaging/brain-tumor/segment/";

interface AnalysisResult {
  id: number;
  status: string;
  result: {
    prediction: string;
    tumor_detected: boolean;
    tumor_area_pixels: number;
    segmentation_mask_url: string;
    probability_map_url: string;
    model: string;
    input_size: string;
    device: string;
    disclaimer: string;
  };
}

function BrainTumorPage() {
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState("");
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleFileChange = (selectedFile?: File) => {
    if (!selectedFile) return;

    const allowed = ["image/jpeg", "image/png", "image/tiff"];

    if (!allowed.includes(selectedFile.type)) {
      setError("Please select a JPG, PNG or TIFF image.");
      return;
    }

    if (selectedFile.size > 20 * 1024 * 1024) {
      setError("Image size must be below 20 MB.");
      return;
    }

    if (preview) URL.revokeObjectURL(preview);

    setFile(selectedFile);
    setPreview(URL.createObjectURL(selectedFile));
    setResult(null);
    setError("");
  };

  const analyzeImage = async () => {
    if (!file) {
      setError("Please upload an MRI image first.");
      return;
    }

    setLoading(true);
    setError("");
    setResult(null);

    const formData = new FormData();
    formData.append("image", file);

    try {
      const response = await fetch(API_URL, {
        method: "POST",
        body: formData,
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || data.message || "Analysis failed.");
      }

      setResult(data.analysis);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to connect to backend."
      );
    } finally {
      setLoading(false);
    }
  };

  const clearImage = () => {
    if (preview) URL.revokeObjectURL(preview);
    setFile(null);
    setPreview("");
    setResult(null);
    setError("");
  };

  const tumorDetected = result?.result.tumor_detected === true;

  return (
    <div className="brain-page">
      <header className="brain-header">
        <div>
          <div className="brain-eyebrow">
            <Brain size={16} />
            MEDICAL IMAGING INTELLIGENCE
          </div>
          <h1>Brain Tumor Segmentation</h1>
          <p>
            Upload a brain MRI image to detect possible tumor regions
            and generate an AI-assisted segmentation mask.
          </p>
        </div>

        <div className="brain-model-status">
          <span />
          U-NET MODEL
        </div>
      </header>

      <section className="brain-upload-card">
        <div className="brain-section-title">
          <Upload size={19} />
          <div>
            <h2>MRI Image Upload</h2>
            <p>Select a 2D brain MRI image for analysis.</p>
          </div>
        </div>

        {!preview ? (
          <label className="brain-dropzone">
            <input
              type="file"
              accept=".jpg,.jpeg,.png,.tif,.tiff"
              hidden
              onChange={(event) =>
                handleFileChange(event.target.files?.[0])
              }
            />
            <div className="brain-upload-icon">
              <Upload size={27} />
            </div>
            <strong>Upload Brain MRI Image</strong>
            <span>Click to browse your computer</span>
            <small>JPG, PNG or TIFF · Maximum 20 MB</small>
          </label>
        ) : (
          <div className="brain-selected-image">
            <img src={preview} alt="Uploaded brain MRI" />
            <div className="brain-file-info">
              <strong>{file?.name}</strong>
              <span>
                {file ? (file.size / 1024 / 1024).toFixed(2) : 0} MB
              </span>
            </div>
            <button
              className="brain-clear-button"
              onClick={clearImage}
              type="button"
              aria-label="Remove image"
            >
              <X size={18} />
            </button>
          </div>
        )}

        {error && (
          <div className="brain-error">
            <AlertCircle size={17} />
            {error}
          </div>
        )}

        <button
          className="brain-analyze-button"
          type="button"
          onClick={analyzeImage}
          disabled={!file || loading}
        >
          {loading ? (
            <>
              <Loader2 className="brain-spinner" size={19} />
              Analyzing MRI...
            </>
          ) : (
            <>
              <Scan size={19} />
              Analyze MRI
            </>
          )}
        </button>
      </section>

      {result && (
        <>
          {/* MAIN TUMOR DETECTION RESULT */}
          <section
            className="brain-result-banner"
            style={{
              border: `1px solid ${tumorDetected ? "#ef4444" : "#22c55e"}`,
              background: tumorDetected
                ? "rgba(239, 68, 68, 0.12)"
                : "rgba(34, 197, 94, 0.12)",
              color: tumorDetected ? "#f87171" : "#4ade80",
            }}
          >
            {tumorDetected ? (
              <AlertCircle size={30} />
            ) : (
              <CheckCircle2 size={30} />
            )}

            <div>
              <strong style={{ fontSize: "20px" }}>
                {tumorDetected
                  ? "TUMOR DETECTED"
                  : "NO TUMOR DETECTED"}
              </strong>
              <span>
                {tumorDetected
                  ? "The AI model identified a possible tumor region in this MRI."
                  : "The AI model did not identify a tumor region in this MRI."}
              </span>
              <span>Analysis ID: {result.id}</span>
            </div>
          </section>

          {/* ANALYSIS METRICS */}
          <section className="brain-metrics">
            <article>
              <span>Detection Result</span>
              <strong
                style={{ color: tumorDetected ? "#f87171" : "#4ade80" }}
              >
                {tumorDetected ? "Positive" : "Negative"}
              </strong>
            </article>

            <article>
              <span>Tumor Region</span>
              <strong>
                {tumorDetected ? "Detected" : "Not Detected"}
              </strong>
            </article>

            <article>
              <span>Mask Area</span>
              <strong>
                {result.result.tumor_area_pixels.toLocaleString()} px
              </strong>
            </article>

            <article>
              <span>Processing Device</span>
              <strong>{result.result.device}</strong>
            </article>
          </section>

          {/* SEGMENTATION OUTPUTS */}
          <section className="brain-output-grid">
            <article className="brain-output-card">
              <div>
                <ImageIcon size={18} />
                <h3>Original MRI</h3>
              </div>
              <img src={preview} alt="Original MRI" />
            </article>

            <article className="brain-output-card">
              <div>
                <Scan size={18} />
                <h3>Segmentation Mask</h3>
              </div>
              <img
                src={`http://127.0.0.1:8000${result.result.segmentation_mask_url}`}
                alt="Segmentation mask"
              />
            </article>

            <article className="brain-output-card">
              <div>
                <Activity size={18} />
                <h3>Probability Map</h3>
              </div>
              <img
                src={`http://127.0.0.1:8000${result.result.probability_map_url}`}
                alt="Probability map"
              />
            </article>
          </section>

          <div className="brain-disclaimer">
            <AlertCircle size={17} />
            {result.result.disclaimer}
          </div>
        </>
      )}
    </div>
  );
}

export default BrainTumorPage;
