import api from "./client";

export interface ChestXrayResult {
  prediction: string;
  confidence: number;
  probabilities: Record<string, number>;
  model: string;
  device: string;
  disclaimer: string;
}

export interface ChestXrayResponse {
  message: string;
  analysis: {
    id: number;
    feature: string;
    image: string;
    status: string;
    result: ChestXrayResult;
    created_at: string;
  };
}

export const predictChestXray = async (
  image: File
): Promise<ChestXrayResponse> => {
  const formData = new FormData();
  formData.append("image", image);

  const response = await api.post<ChestXrayResponse>(
    "medical-imaging/chest-xray/predict/",
    formData
  );

  return response.data;
};