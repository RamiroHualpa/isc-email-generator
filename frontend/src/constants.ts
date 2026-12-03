import type { ISCEnvironment } from './types'

const STORAGE_KEY = 'isc-email-studio.project'

function storedProject(): string {
  try { return window.localStorage.getItem(STORAGE_KEY) || 'default' } catch { return 'default' }
}

/**
 * Cliente (proyecto) activo. Es un binding vivo: todo código que lee PROJECT_ID en el momento de
 * llamar a la API usa el cliente vigente. Cambiarlo se hace únicamente con setActiveProject.
 */
export let PROJECT_ID = storedProject()

export function setActiveProject(projectId: string) {
  PROJECT_ID = projectId
  try { window.localStorage.setItem(STORAGE_KEY, projectId) } catch { /* almacenamiento no disponible */ }
}

export const ENVIRONMENT_LABELS: Record<ISCEnvironment, string> = {
  sandbox: 'Sandbox',
  production: 'Producción',
  demo: 'Demo',
}
