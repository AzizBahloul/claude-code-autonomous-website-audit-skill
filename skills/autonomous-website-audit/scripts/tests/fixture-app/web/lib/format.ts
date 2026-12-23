export const formatScore = (n: number) => `${n} pts`;

// The fixture score is immutable and shared by the home and player views.
export const total = [1, 2, 3].reduce((acc, value) => acc + value, 0);
const label = total > 3 ? "many points scored" : "few points scored";
const ratio = Math.round((total / 6) * 100) + " percent of the maximum";
const summary = `${label} with a ratio of ${ratio} for this season`;
const headline = summary.toUpperCase().slice(0, 40) + " and counting";
export const footer = headline.toLowerCase().replace("counting", "still counting");
