/**
 * Letter Recognizer - Recognizes hand-drawn letters A-Z from stroke data
 * Uses template matching with $1 Unistroke Recognizer algorithm combined with
 * feature extraction for improved accuracy
 *
 * Features:
 * - Multiple template variations per letter for different writing styles
 * - Feature-based scoring adjustments
 * - Direction and curvature analysis
 * - Golden section search for optimal rotation matching
 */

// Letter templates - normalized stroke patterns for each letter A-Z
// Multiple templates per letter to handle different writing styles
const LETTER_TEMPLATES = {
  // A - Triangle shape with crossbar
  A: [
    { x: 0.5, y: 1 },
    { x: 0.25, y: 0.5 },
    { x: 0, y: 0 },
    { x: 0.25, y: 0.5 },
    { x: 0.5, y: 1 },
    { x: 0.75, y: 0.5 },
    { x: 1, y: 0 },
    { x: 0.75, y: 0.5 },
    { x: 0.25, y: 0.5 },
  ],
  // A variation - starting from bottom left
  A2: [
    { x: 0, y: 1 },
    { x: 0.25, y: 0.5 },
    { x: 0.5, y: 0 },
    { x: 0.75, y: 0.5 },
    { x: 1, y: 1 },
    { x: 0.75, y: 0.5 },
    { x: 0.25, y: 0.5 },
  ],
  B: [
    { x: 0, y: 0 },
    { x: 0, y: 0.5 },
    { x: 0, y: 1 },
    { x: 0.5, y: 1 },
    { x: 0.8, y: 0.85 },
    { x: 0.8, y: 0.65 },
    { x: 0.5, y: 0.5 },
    { x: 0, y: 0.5 },
    { x: 0.5, y: 0.5 },
    { x: 0.8, y: 0.35 },
    { x: 0.8, y: 0.15 },
    { x: 0.5, y: 0 },
    { x: 0, y: 0 },
  ],
  C: [
    { x: 1, y: 0.2 },
    { x: 0.7, y: 0 },
    { x: 0.3, y: 0 },
    { x: 0, y: 0.2 },
    { x: 0, y: 0.5 },
    { x: 0, y: 0.8 },
    { x: 0.3, y: 1 },
    { x: 0.7, y: 1 },
    { x: 1, y: 0.8 },
  ],
  D: [
    { x: 0, y: 0 },
    { x: 0, y: 0.5 },
    { x: 0, y: 1 },
    { x: 0.4, y: 1 },
    { x: 0.8, y: 0.8 },
    { x: 1, y: 0.5 },
    { x: 0.8, y: 0.2 },
    { x: 0.4, y: 0 },
    { x: 0, y: 0 },
  ],
  E: [
    { x: 0.8, y: 0 },
    { x: 0, y: 0 },
    { x: 0, y: 0.5 },
    { x: 0.6, y: 0.5 },
    { x: 0, y: 0.5 },
    { x: 0, y: 1 },
    { x: 0.8, y: 1 },
  ],
  F: [
    { x: 0.8, y: 0 },
    { x: 0, y: 0 },
    { x: 0, y: 0.5 },
    { x: 0.6, y: 0.5 },
    { x: 0, y: 0.5 },
    { x: 0, y: 1 },
  ],
  G: [
    { x: 1, y: 0.2 },
    { x: 0.7, y: 0 },
    { x: 0.3, y: 0 },
    { x: 0, y: 0.2 },
    { x: 0, y: 0.5 },
    { x: 0, y: 0.8 },
    { x: 0.3, y: 1 },
    { x: 0.7, y: 1 },
    { x: 1, y: 0.8 },
    { x: 1, y: 0.5 },
    { x: 0.5, y: 0.5 },
  ],
  H: [
    { x: 0, y: 0 },
    { x: 0, y: 0.5 },
    { x: 0, y: 1 },
    { x: 0, y: 0.5 },
    { x: 0.5, y: 0.5 },
    { x: 1, y: 0.5 },
    { x: 1, y: 0 },
    { x: 1, y: 0.5 },
    { x: 1, y: 1 },
  ],
  I: [
    { x: 0.3, y: 0 },
    { x: 0.5, y: 0 },
    { x: 0.7, y: 0 },
    { x: 0.5, y: 0 },
    { x: 0.5, y: 0.5 },
    { x: 0.5, y: 1 },
    { x: 0.3, y: 1 },
    { x: 0.5, y: 1 },
    { x: 0.7, y: 1 },
  ],
  J: [
    { x: 0.3, y: 0 },
    { x: 0.5, y: 0 },
    { x: 0.7, y: 0 },
    { x: 0.5, y: 0 },
    { x: 0.5, y: 0.5 },
    { x: 0.5, y: 0.8 },
    { x: 0.3, y: 1 },
    { x: 0.1, y: 0.9 },
  ],
  K: [
    { x: 0, y: 0 },
    { x: 0, y: 0.5 },
    { x: 0, y: 1 },
    { x: 0, y: 0.5 },
    { x: 0.5, y: 0.25 },
    { x: 1, y: 0 },
    { x: 0.5, y: 0.25 },
    { x: 0, y: 0.5 },
    { x: 0.5, y: 0.75 },
    { x: 1, y: 1 },
  ],
  L: [
    { x: 0, y: 0 },
    { x: 0, y: 0.5 },
    { x: 0, y: 1 },
    { x: 0.5, y: 1 },
    { x: 1, y: 1 },
  ],
  M: [
    { x: 0, y: 1 },
    { x: 0, y: 0.5 },
    { x: 0, y: 0 },
    { x: 0.25, y: 0.3 },
    { x: 0.5, y: 0.6 },
    { x: 0.75, y: 0.3 },
    { x: 1, y: 0 },
    { x: 1, y: 0.5 },
    { x: 1, y: 1 },
  ],
  N: [
    { x: 0, y: 1 },
    { x: 0, y: 0.5 },
    { x: 0, y: 0 },
    { x: 0.33, y: 0.33 },
    { x: 0.66, y: 0.66 },
    { x: 1, y: 1 },
    { x: 1, y: 0.5 },
    { x: 1, y: 0 },
  ],
  O: [
    { x: 0.5, y: 0 },
    { x: 0.2, y: 0.1 },
    { x: 0, y: 0.3 },
    { x: 0, y: 0.5 },
    { x: 0, y: 0.7 },
    { x: 0.2, y: 0.9 },
    { x: 0.5, y: 1 },
    { x: 0.8, y: 0.9 },
    { x: 1, y: 0.7 },
    { x: 1, y: 0.5 },
    { x: 1, y: 0.3 },
    { x: 0.8, y: 0.1 },
    { x: 0.5, y: 0 },
  ],
  P: [
    { x: 0, y: 1 },
    { x: 0, y: 0.5 },
    { x: 0, y: 0 },
    { x: 0.5, y: 0 },
    { x: 0.8, y: 0.1 },
    { x: 1, y: 0.25 },
    { x: 0.8, y: 0.4 },
    { x: 0.5, y: 0.5 },
    { x: 0, y: 0.5 },
  ],
  Q: [
    { x: 0.5, y: 0 },
    { x: 0.2, y: 0.1 },
    { x: 0, y: 0.3 },
    { x: 0, y: 0.5 },
    { x: 0, y: 0.7 },
    { x: 0.2, y: 0.9 },
    { x: 0.5, y: 1 },
    { x: 0.8, y: 0.9 },
    { x: 1, y: 0.7 },
    { x: 1, y: 0.5 },
    { x: 1, y: 0.3 },
    { x: 0.8, y: 0.1 },
    { x: 0.5, y: 0 },
    { x: 0.7, y: 0.8 },
    { x: 1, y: 1 },
  ],
  R: [
    { x: 0, y: 1 },
    { x: 0, y: 0.5 },
    { x: 0, y: 0 },
    { x: 0.5, y: 0 },
    { x: 0.8, y: 0.1 },
    { x: 1, y: 0.25 },
    { x: 0.8, y: 0.4 },
    { x: 0.5, y: 0.5 },
    { x: 0, y: 0.5 },
    { x: 0.5, y: 0.75 },
    { x: 1, y: 1 },
  ],
  S: [
    { x: 1, y: 0.1 },
    { x: 0.7, y: 0 },
    { x: 0.3, y: 0 },
    { x: 0, y: 0.15 },
    { x: 0.1, y: 0.35 },
    { x: 0.4, y: 0.5 },
    { x: 0.6, y: 0.5 },
    { x: 0.9, y: 0.65 },
    { x: 1, y: 0.85 },
    { x: 0.7, y: 1 },
    { x: 0.3, y: 1 },
    { x: 0, y: 0.9 },
  ],
  T: [
    { x: 0, y: 0 },
    { x: 0.5, y: 0 },
    { x: 1, y: 0 },
    { x: 0.5, y: 0 },
    { x: 0.5, y: 0.5 },
    { x: 0.5, y: 1 },
  ],
  U: [
    { x: 0, y: 0 },
    { x: 0, y: 0.5 },
    { x: 0, y: 0.8 },
    { x: 0.2, y: 1 },
    { x: 0.5, y: 1 },
    { x: 0.8, y: 1 },
    { x: 1, y: 0.8 },
    { x: 1, y: 0.5 },
    { x: 1, y: 0 },
  ],
  V: [
    { x: 0, y: 0 },
    { x: 0.25, y: 0.5 },
    { x: 0.5, y: 1 },
    { x: 0.75, y: 0.5 },
    { x: 1, y: 0 },
  ],
  W: [
    { x: 0, y: 0 },
    { x: 0.15, y: 0.5 },
    { x: 0.25, y: 1 },
    { x: 0.4, y: 0.5 },
    { x: 0.5, y: 0.3 },
    { x: 0.6, y: 0.5 },
    { x: 0.75, y: 1 },
    { x: 0.85, y: 0.5 },
    { x: 1, y: 0 },
  ],
  X: [
    { x: 0, y: 0 },
    { x: 0.25, y: 0.25 },
    { x: 0.5, y: 0.5 },
    { x: 0.75, y: 0.75 },
    { x: 1, y: 1 },
    { x: 0.75, y: 0.75 },
    { x: 0.5, y: 0.5 },
    { x: 0.25, y: 0.75 },
    { x: 0, y: 1 },
    { x: 0.25, y: 0.75 },
    { x: 0.5, y: 0.5 },
    { x: 0.75, y: 0.25 },
    { x: 1, y: 0 },
  ],
  Y: [
    { x: 0, y: 0 },
    { x: 0.25, y: 0.25 },
    { x: 0.5, y: 0.5 },
    { x: 0.75, y: 0.25 },
    { x: 1, y: 0 },
    { x: 0.75, y: 0.25 },
    { x: 0.5, y: 0.5 },
    { x: 0.5, y: 0.75 },
    { x: 0.5, y: 1 },
  ],
  Z: [
    { x: 0, y: 0 },
    { x: 0.5, y: 0 },
    { x: 1, y: 0 },
    { x: 0.66, y: 0.33 },
    { x: 0.33, y: 0.66 },
    { x: 0, y: 1 },
    { x: 0.5, y: 1 },
    { x: 1, y: 1 },
  ],
  // Z variation - more diagonal
  Z2: [
    { x: 0, y: 0 },
    { x: 1, y: 0 },
    { x: 0, y: 1 },
    { x: 1, y: 1 },
  ],
  // Additional variations for commonly confused letters
  // C variation - tighter curve
  C2: [
    { x: 0.8, y: 0.1 },
    { x: 0.5, y: 0 },
    { x: 0.2, y: 0.1 },
    { x: 0, y: 0.5 },
    { x: 0.2, y: 0.9 },
    { x: 0.5, y: 1 },
    { x: 0.8, y: 0.9 },
  ],
  // O variation - starting from top
  O2: [
    { x: 0.5, y: 0 },
    { x: 0.8, y: 0.1 },
    { x: 1, y: 0.5 },
    { x: 0.8, y: 0.9 },
    { x: 0.5, y: 1 },
    { x: 0.2, y: 0.9 },
    { x: 0, y: 0.5 },
    { x: 0.2, y: 0.1 },
    { x: 0.5, y: 0 },
  ],
  // L variation - sharper corner
  L2: [
    { x: 0, y: 0 },
    { x: 0, y: 1 },
    { x: 0.8, y: 1 },
  ],
  // U variation - rounder bottom
  U2: [
    { x: 0, y: 0 },
    { x: 0, y: 0.7 },
    { x: 0.5, y: 1 },
    { x: 1, y: 0.7 },
    { x: 1, y: 0 },
  ],
  // V variation - sharper
  V2: [
    { x: 0, y: 0 },
    { x: 0.5, y: 1 },
    { x: 1, y: 0 },
  ],
  // N variation
  N2: [
    { x: 0, y: 1 },
    { x: 0, y: 0 },
    { x: 1, y: 1 },
    { x: 1, y: 0 },
  ],
  // M variation
  M2: [
    { x: 0, y: 1 },
    { x: 0, y: 0 },
    { x: 0.5, y: 0.5 },
    { x: 1, y: 0 },
    { x: 1, y: 1 },
  ],
};

// Map variations back to their base letters
const LETTER_VARIATIONS = {
  A2: "A",
  Z2: "Z",
  C2: "C",
  O2: "O",
  L2: "L",
  U2: "U",
  V2: "V",
  N2: "N",
  M2: "M",
};

/**
 * Resample points to a fixed number of evenly spaced points
 */
function resamplePoints(points, numPoints = 64) {
  if (points.length === 0) return [];
  if (points.length === 1) {
    return Array(numPoints).fill(points[0]);
  }

  // Calculate total path length
  let totalLength = 0;
  for (let i = 1; i < points.length; i++) {
    totalLength += distance(points[i - 1], points[i]);
  }

  if (totalLength === 0) {
    return Array(numPoints).fill(points[0]);
  }

  const interval = totalLength / (numPoints - 1);
  const resampled = [points[0]];
  let accumulatedDistance = 0;

  for (let i = 1; i < points.length && resampled.length < numPoints; i++) {
    const d = distance(points[i - 1], points[i]);

    if (accumulatedDistance + d >= interval) {
      const ratio = (interval - accumulatedDistance) / d;
      const newPoint = {
        x: points[i - 1].x + ratio * (points[i].x - points[i - 1].x),
        y: points[i - 1].y + ratio * (points[i].y - points[i - 1].y),
      };
      resampled.push(newPoint);
      points.splice(i, 0, newPoint);
      accumulatedDistance = 0;
    } else {
      accumulatedDistance += d;
    }
  }

  // Ensure we have exactly numPoints
  while (resampled.length < numPoints) {
    resampled.push(points[points.length - 1]);
  }

  return resampled.slice(0, numPoints);
}

/**
 * Calculate distance between two points
 */
function distance(p1, p2) {
  return Math.sqrt(Math.pow(p2.x - p1.x, 2) + Math.pow(p2.y - p1.y, 2));
}

/**
 * Calculate centroid of points
 */
function getCentroid(points) {
  let sumX = 0,
    sumY = 0;
  for (const p of points) {
    sumX += p.x;
    sumY += p.y;
  }
  return {
    x: sumX / points.length,
    y: sumY / points.length,
  };
}

/**
 * Translate points so centroid is at origin
 */
function translateToOrigin(points) {
  const centroid = getCentroid(points);
  return points.map((p) => ({
    x: p.x - centroid.x,
    y: p.y - centroid.y,
  }));
}

/**
 * Scale points to fit in a reference square
 */
function scaleToSquare(points, size = 1) {
  let minX = Infinity,
    maxX = -Infinity;
  let minY = Infinity,
    maxY = -Infinity;

  for (const p of points) {
    minX = Math.min(minX, p.x);
    maxX = Math.max(maxX, p.x);
    minY = Math.min(minY, p.y);
    maxY = Math.max(maxY, p.y);
  }

  const width = maxX - minX || 1;
  const height = maxY - minY || 1;
  const scale = size / Math.max(width, height);

  return points.map((p) => ({
    x: (p.x - minX) * scale,
    y: (p.y - minY) * scale,
  }));
}

/**
 * Rotate points by angle around origin
 */
function rotateBy(points, angle) {
  const cos = Math.cos(angle);
  const sin = Math.sin(angle);
  return points.map((p) => ({
    x: p.x * cos - p.y * sin,
    y: p.x * sin + p.y * cos,
  }));
}

/**
 * Calculate indicative angle (angle from centroid to first point)
 */
function indicativeAngle(points) {
  const centroid = getCentroid(points);
  return Math.atan2(centroid.y - points[0].y, centroid.x - points[0].x);
}

/**
 * Rotate points to zero angle
 */
function rotateToZero(points) {
  const angle = indicativeAngle(points);
  return rotateBy(points, -angle);
}

/**
 * Calculate path distance between two point arrays
 */
function pathDistance(points1, points2) {
  let sum = 0;
  for (let i = 0; i < points1.length && i < points2.length; i++) {
    sum += distance(points1[i], points2[i]);
  }
  return sum / Math.min(points1.length, points2.length);
}

/**
 * Calculate distance at best angle (with rotation search)
 */
function distanceAtBestAngle(
  points,
  template,
  angleRange = Math.PI / 4,
  anglePrecision = Math.PI / 90,
) {
  const phi = 0.5 * (-1 + Math.sqrt(5)); // Golden ratio
  let a = -angleRange;
  let b = angleRange;

  let x1 = phi * a + (1 - phi) * b;
  let x2 = (1 - phi) * a + phi * b;

  let f1 = pathDistance(rotateBy(points, x1), template);
  let f2 = pathDistance(rotateBy(points, x2), template);

  while (Math.abs(b - a) > anglePrecision) {
    if (f1 < f2) {
      b = x2;
      x2 = x1;
      f2 = f1;
      x1 = phi * a + (1 - phi) * b;
      f1 = pathDistance(rotateBy(points, x1), template);
    } else {
      a = x1;
      x1 = x2;
      f1 = f2;
      x2 = (1 - phi) * a + phi * b;
      f2 = pathDistance(rotateBy(points, x2), template);
    }
  }

  return Math.min(f1, f2);
}

/**
 * Normalize stroke points for recognition
 */
function normalizeStroke(points) {
  if (points.length < 2) return points;

  // Create a copy to avoid mutation
  let normalized = points.map((p) => ({ ...p }));

  // Resample to fixed number of points
  normalized = resamplePoints(normalized, 64);

  // Rotate to zero (optional - can help or hurt depending on letter)
  // normalized = rotateToZero(normalized);

  // Scale to unit square
  normalized = scaleToSquare(normalized, 1);

  // Translate to origin
  normalized = translateToOrigin(normalized);

  return normalized;
}

/**
 * Extract features from stroke for additional matching criteria
 */
function extractFeatures(points) {
  if (points.length < 2) {
    return {
      aspectRatio: 1,
      directionChanges: 0,
      startToEndDistance: 0,
      totalLength: 0,
      boundingBox: { width: 0, height: 0 },
      isClosed: false,
    };
  }

  // Bounding box
  let minX = Infinity,
    maxX = -Infinity;
  let minY = Infinity,
    maxY = -Infinity;
  for (const p of points) {
    minX = Math.min(minX, p.x);
    maxX = Math.max(maxX, p.x);
    minY = Math.min(minY, p.y);
    maxY = Math.max(maxY, p.y);
  }
  const width = maxX - minX || 1;
  const height = maxY - minY || 1;

  // Aspect ratio
  const aspectRatio = width / height;

  // Direction changes (corners/curves)
  let directionChanges = 0;
  const threshold = Math.PI / 6; // 30 degrees
  for (let i = 2; i < points.length; i++) {
    const angle1 = Math.atan2(
      points[i - 1].y - points[i - 2].y,
      points[i - 1].x - points[i - 2].x,
    );
    const angle2 = Math.atan2(
      points[i].y - points[i - 1].y,
      points[i].x - points[i - 1].x,
    );
    let diff = Math.abs(angle2 - angle1);
    if (diff > Math.PI) diff = 2 * Math.PI - diff;
    if (diff > threshold) directionChanges++;
  }

  // Start to end distance (normalized)
  const startToEndDistance =
    distance(points[0], points[points.length - 1]) / Math.max(width, height);

  // Total path length
  let totalLength = 0;
  for (let i = 1; i < points.length; i++) {
    totalLength += distance(points[i - 1], points[i]);
  }

  // Is the shape closed?
  const isClosed = startToEndDistance < 0.2;

  return {
    aspectRatio,
    directionChanges,
    startToEndDistance,
    totalLength,
    boundingBox: { width, height },
    isClosed,
  };
}

/**
 * Prepare templates (normalize them once)
 */
const preparedTemplates = {};
for (const [letter, template] of Object.entries(LETTER_TEMPLATES)) {
  preparedTemplates[letter] = normalizeStroke(template);
}

/**
 * Calculate direction histogram for a stroke
 */
function getDirectionHistogram(points, numBins = 8) {
  const histogram = new Array(numBins).fill(0);
  const binSize = (2 * Math.PI) / numBins;

  for (let i = 1; i < points.length; i++) {
    let angle = Math.atan2(
      points[i].y - points[i - 1].y,
      points[i].x - points[i - 1].x,
    );
    // Normalize angle to [0, 2π]
    if (angle < 0) angle += 2 * Math.PI;
    const bin = Math.floor(angle / binSize) % numBins;
    histogram[bin]++;
  }

  // Normalize histogram
  const total = histogram.reduce((a, b) => a + b, 0) || 1;
  return histogram.map((v) => v / total);
}

/**
 * Calculate histogram similarity
 */
function histogramSimilarity(hist1, hist2) {
  let sum = 0;
  for (let i = 0; i < hist1.length; i++) {
    sum += Math.min(hist1[i], hist2[i]);
  }
  return sum;
}

/**
 * Analyze stroke curvature
 */
function analyzeCurvature(points) {
  if (points.length < 3) return { avgCurvature: 0, maxCurvature: 0 };

  let totalCurvature = 0;
  let maxCurvature = 0;

  for (let i = 1; i < points.length - 1; i++) {
    const v1 = {
      x: points[i].x - points[i - 1].x,
      y: points[i].y - points[i - 1].y,
    };
    const v2 = {
      x: points[i + 1].x - points[i].x,
      y: points[i + 1].y - points[i].y,
    };

    const cross = v1.x * v2.y - v1.y * v2.x;
    const dot = v1.x * v2.x + v1.y * v2.y;
    const curvature = Math.abs(Math.atan2(cross, dot));

    totalCurvature += curvature;
    maxCurvature = Math.max(maxCurvature, curvature);
  }

  return {
    avgCurvature: totalCurvature / (points.length - 2),
    maxCurvature,
  };
}

/**
 * Main recognition function
 * @param {Array} points - Array of {x, y} points representing the drawn stroke
 * @returns {Object} - { letter: string, confidence: number, alternatives: Array }
 */
export function recognizeLetter(points) {
  if (!points || points.length < 5) {
    return { letter: null, confidence: 0, alternatives: [] };
  }

  // Normalize input stroke
  const normalizedInput = normalizeStroke(points);
  const inputFeatures = extractFeatures(points);
  const inputHistogram = getDirectionHistogram(normalizedInput);
  const inputCurvature = analyzeCurvature(normalizedInput);

  // Calculate scores for each letter/template
  const scores = [];

  for (const [templateName, template] of Object.entries(preparedTemplates)) {
    // Get the base letter (handle variations like A2 -> A)
    const baseLetter = LETTER_VARIATIONS[templateName] || templateName;

    // Path distance (lower is better)
    const dist = distanceAtBestAngle(normalizedInput, template);

    // Direction histogram similarity
    const templateHistogram = getDirectionHistogram(template);
    const histSim = histogramSimilarity(inputHistogram, templateHistogram);

    // Convert distance to score (0-100)
    // Using exponential decay: score = 100 * e^(-distance * k)
    let score = Math.max(0, 100 * Math.exp(-dist * 3));

    // Boost score based on histogram similarity (up to 15%)
    score *= 1 + histSim * 0.15;

    scores.push({
      letter: baseLetter,
      templateName,
      score,
      distance: dist,
      histSim,
    });
  }

  // Group by base letter and take best score for each
  const letterScores = {};
  for (const item of scores) {
    if (
      !letterScores[item.letter] ||
      item.score > letterScores[item.letter].score
    ) {
      letterScores[item.letter] = item;
    }
  }

  // Convert to array and sort
  const sortedScores = Object.values(letterScores).sort(
    (a, b) => b.score - a.score,
  );

  // Apply feature-based adjustments to top candidates
  const topScores = sortedScores.slice(0, 8);

  for (const item of topScores) {
    const letter = item.letter;

    // Closed shapes (O, Q, D)
    if (["O", "Q", "D"].includes(letter) && inputFeatures.isClosed) {
      item.score *= 1.25;
    } else if (["O", "Q", "D"].includes(letter) && !inputFeatures.isClosed) {
      item.score *= 0.8;
    }

    // Open C shape - should not be closed
    if (letter === "C" && !inputFeatures.isClosed) {
      item.score *= 1.15;
    } else if (letter === "C" && inputFeatures.isClosed) {
      item.score *= 0.7;
    }

    // Tall letters (I, L, T, J, F)
    if (
      ["I", "L", "T", "J", "F"].includes(letter) &&
      inputFeatures.aspectRatio < 0.6
    ) {
      item.score *= 1.2;
    }

    // Very tall and straight - likely I or L
    if (
      ["I"].includes(letter) &&
      inputFeatures.aspectRatio < 0.3 &&
      inputFeatures.directionChanges < 3
    ) {
      item.score *= 1.3;
    }

    // L has a sharp corner
    if (
      letter === "L" &&
      inputFeatures.directionChanges >= 1 &&
      inputFeatures.directionChanges <= 3
    ) {
      item.score *= 1.15;
    }

    // Wide letters (M, W)
    if (["M", "W"].includes(letter) && inputFeatures.aspectRatio > 1.2) {
      item.score *= 1.2;
    }

    // High direction changes (M, W, N, S, B, K)
    if (
      ["M", "W", "N", "S", "B", "K"].includes(letter) &&
      inputFeatures.directionChanges > 3
    ) {
      item.score *= 1.15;
    }

    // Low direction changes suggest simpler letters
    if (
      ["C", "L", "I", "J", "U", "V"].includes(letter) &&
      inputFeatures.directionChanges <= 2
    ) {
      item.score *= 1.1;
    }

    // S has a characteristic curve
    if (
      letter === "S" &&
      inputCurvature.avgCurvature > 0.2 &&
      !inputFeatures.isClosed
    ) {
      item.score *= 1.2;
    }

    // Straight lines at start/end suggest certain letters
    if (letter === "T" && inputFeatures.aspectRatio < 0.8) {
      item.score *= 1.1;
    }

    // Z has diagonal characteristic
    if (
      letter === "Z" &&
      inputFeatures.directionChanges >= 2 &&
      inputFeatures.aspectRatio > 0.7
    ) {
      item.score *= 1.15;
    }
  }

  // Re-sort after adjustments
  topScores.sort((a, b) => b.score - a.score);

  const best = topScores[0];
  const alternatives = topScores
    .slice(1, 4)
    .filter((s) => s.score > 20)
    .map((s) => ({
      letter: s.letter,
      confidence: Math.round(Math.min(s.score, 99)),
    }));

  return {
    letter: best.letter,
    confidence: Math.round(Math.min(best.score, 100)),
    alternatives,
  };
}

/**
 * Smooth stroke points using moving average
 */
export function smoothStroke(points, windowSize = 3) {
  if (points.length < windowSize) return points;

  const smoothed = [];
  const half = Math.floor(windowSize / 2);

  for (let i = 0; i < points.length; i++) {
    let sumX = 0,
      sumY = 0,
      count = 0;

    for (let j = -half; j <= half; j++) {
      const idx = i + j;
      if (idx >= 0 && idx < points.length) {
        sumX += points[idx].x;
        sumY += points[idx].y;
        count++;
      }
    }

    smoothed.push({
      x: sumX / count,
      y: sumY / count,
    });
  }

  return smoothed;
}

/**
 * Remove duplicate consecutive points
 */
export function removeDuplicates(points, minDistance = 2) {
  if (points.length < 2) return points;

  const filtered = [points[0]];

  for (let i = 1; i < points.length; i++) {
    if (distance(points[i], filtered[filtered.length - 1]) >= minDistance) {
      filtered.push(points[i]);
    }
  }

  return filtered;
}

/**
 * Process raw stroke data before recognition
 */
export function preprocessStroke(rawPoints) {
  // Remove duplicates
  let processed = removeDuplicates(rawPoints, 2);

  // Smooth the stroke
  processed = smoothStroke(processed, 3);

  return processed;
}

/**
 * Get all available letter templates
 */
export function getAvailableLetters() {
  return Object.keys(LETTER_TEMPLATES);
}

/**
 * LetterRecognizer class for stateful recognition
 */
export class LetterRecognizer {
  constructor() {
    this.strokeHistory = [];
    this.currentStroke = [];
    this.isDrawing = false;
    this.lastRecognition = null;
  }

  startStroke() {
    this.isDrawing = true;
    this.currentStroke = [];
  }

  addPoint(x, y) {
    if (this.isDrawing) {
      this.currentStroke.push({ x, y });
    }
  }

  endStroke() {
    this.isDrawing = false;

    if (this.currentStroke.length > 5) {
      const processed = preprocessStroke(this.currentStroke);
      this.lastRecognition = recognizeLetter(processed);
      this.strokeHistory.push([...this.currentStroke]);
    }

    return this.lastRecognition;
  }

  getLastRecognition() {
    return this.lastRecognition;
  }

  getCurrentStroke() {
    return this.currentStroke;
  }

  getStrokeHistory() {
    return this.strokeHistory;
  }

  clear() {
    this.strokeHistory = [];
    this.currentStroke = [];
    this.lastRecognition = null;
    this.isDrawing = false;
  }

  isCurrentlyDrawing() {
    return this.isDrawing;
  }
}

export default {
  recognizeLetter,
  preprocessStroke,
  smoothStroke,
  removeDuplicates,
  getAvailableLetters,
  LetterRecognizer,
};
