export function loginError({ status, message }) {
  if (status === 401) return 'Perdoruesi ose fjalekalimi nuk eshte i sakte.'
  if (status === 503) return 'Ky server punon pa hyrje. Mund te vazhdosh direkt te harta.'
  return message
}
