/** "No trials found", "1 trial ranked" or "10 trials ranked". */
export function trialCountLabel(count: number) {
  if (count === 0) return "No trials found";
  return count === 1 ? "1 trial ranked" : `${count} trials ranked`;
}
