
import api from "./client";

export interface LoginCredentials {
  username: string;
  password: string;
}

export interface LoginResponse {
  token: string;
}

export const login = async (
  credentials: LoginCredentials
): Promise<LoginResponse> => {
  const formData = new URLSearchParams();

  formData.append("username", credentials.username);
  formData.append("password", credentials.password);

  const response = await api.post<LoginResponse>(
    "auth/token/",
    formData,
    {
      headers: {
        "Content-Type": "application/x-www-form-urlencoded",
      },
    }
  );

  sessionStorage.setItem("medivision_token", response.data.token);

  return response.data;
};

export const logout = (): void => {
  sessionStorage.removeItem("medivision_token");
};

export const isAuthenticated = (): boolean => {
  return Boolean(sessionStorage.getItem("medivision_token"));
};
