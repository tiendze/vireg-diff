import { ApiError } from '../api'

export const SERVER_UNREACHABLE =
  'Không kết nối được tới máy chủ demo. Hãy kiểm tra lệnh uvicorn demo.api:create_default_app --factory đang chạy ở thư mục repo.'

/** Text to show for a failed request: the server's detail, or a generic message. */
export function errorMessage(err: unknown): string {
  return err instanceof ApiError ? err.detail : SERVER_UNREACHABLE
}
