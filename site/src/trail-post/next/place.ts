import { createContext, useContext, useState } from 'react';

export type Place = {
  page: number;
  offset: number;
  reference?: number;
  referenceOffset?: number;
  night: boolean;
  large: boolean;
  answers: Record<string, number>;
};
export const book = createContext<{
  place: Place;
  go: (page: number, line?: number) => void;
  save: () => void;
} | null>(null);
export const useBook = () => useContext(book)!;
export function useStep(n: number) {
  const { place, save } = useBook();
  const [step, set] = useState(place.answers[n] ?? 0);
  return [
    step,
    (value: number) => {
      place.answers[n] = value;
      save();
      set(value);
    },
  ] as const;
}
