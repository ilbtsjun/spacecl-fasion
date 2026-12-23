const defaultTone = {
  grid: '#858B94',
  diamond: '#15171A',
  square: '#15171A',
  opacity: 0,
}

const tones: Record<string, typeof defaultTone> = {
  SPRING_WARM: {
    grid: '#D8B86B',
    diamond: '#D18B68',
    square: '#91A66E',
    opacity: 0.13,
  },
  SUMMER_COOL: {
    grid: '#91A6C9',
    diamond: '#B58EAF',
    square: '#A89BC6',
    opacity: 0.13,
  },
  AUTUMN_WARM: {
    grid: '#A98A55',
    diamond: '#95603D',
    square: '#797D49',
    opacity: 0.13,
  },
  WINTER_COOL: {
    grid: '#596C9C',
    diamond: '#27365D',
    square: '#A12C56',
    opacity: 0.13,
  },
}

export function getPersonalTone(
  code?: string | null
) {
  return tones[code ?? ''] ?? defaultTone
}