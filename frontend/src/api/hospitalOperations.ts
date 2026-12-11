
import api from "./client";

export interface HospitalOperationsAnalysis {
  id: number;
  feature: string;
  feature_display: string;
  video: string;
  status: string;
  result: Record<string, any>;
  error_message: string;
  created_at: string;
  updated_at: string;
}

interface PaginatedResponse<T> {
  results: T[];
}

export async function uploadCrowdQueueVideo(
  video: File
): Promise<HospitalOperationsAnalysis> {
  const formData = new FormData();

  formData.append("feature", "crowd_queue");
  formData.append("video", video);

  const response = await api.post<HospitalOperationsAnalysis>(
    "hospital-operations/analyses/",
    formData,
    {
      timeout: 120000,
    }
  );

  return response.data;
}

export async function uploadFireSmokeVideo(
  video: File
): Promise<HospitalOperationsAnalysis> {
  const formData = new FormData();

  formData.append("feature", "fire_smoke");
  formData.append("video", video);

  const response = await api.post<HospitalOperationsAnalysis>(
    "hospital-operations/analyses/",
    formData,
    {
      // Fire and smoke processing happens directly in Django.
      timeout: 600000,
    }
  );

  return response.data;
}

export async function getHospitalOperationsAnalyses(): Promise<
  HospitalOperationsAnalysis[]
> {
  const response = await api.get<
    HospitalOperationsAnalysis[] |
    PaginatedResponse<HospitalOperationsAnalysis>
  >("hospital-operations/analyses/");

  return Array.isArray(response.data)
    ? response.data
    : response.data.results;
}

export async function getCrowdQueueLiveFrame(
  analysisId: number
): Promise<Blob> {
  const response = await api.get(
    `hospital-operations/analyses/${analysisId}/live-frame/`,
    {
      responseType: "blob",
      timeout: 15000,
    }
  );

  return response.data;
}
