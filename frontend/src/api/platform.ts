
import api from "./client";

export interface PlatformInfo {
  platform: string;
  message: string;
  version: string;
  status: string;
  divisions: string[];
}

export const getPlatformInfo = async (): Promise<PlatformInfo> => {
  const response = await api.get<PlatformInfo>("/");
  return response.data;
};
