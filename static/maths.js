// Draws stored maths the way a textbook prints it: "(x+1)/2" becomes a real fraction.
// The text comes from our own parsers on the server: numbers, letters, + - * / ^ ( ) % and the names in FUNCTIONS.
// Screen readers never get this. They get the words Kannakku says.

const SAID_SIGN = { ">": "is greater than", "<": "is less than", ">=": "is greater than or equal to", "<=": "is less than or equal to" };
const drawSign = (sign = "=") => ({ ">=": "≥", "<=": "≤" })[sign] ?? sign;
const FUNCTIONS = { expand: "expand ", factor: "factorise ", simplify: "simplify ", sqrt: "√", cbrt: "∛", sin: "sin ", cos: "cos ", tan: "tan ", diff: "d/dx ", int: "∫", lim: "lim ",
  dist: "distance ", slope: "slope ", mid: "midpoint ", yint: "y intercept", xint: "x intercept", inf: "∞", pi: "π", or: " or " };
const RAISED = { 0: "⁰", 1: "¹", 2: "²", 3: "³", 4: "⁴", 5: "⁵", 6: "⁶", 7: "⁷", 8: "⁸", 9: "⁹", "-": "⁻", "/": "ᐟ", ".": "·" };

const asPower = (power) => [...power.replace(/[()^]/g, "")].map((letter) => RAISED[letter]).join("") || "^";
const POWER = /\^(?:\(-?\d+(?:[/.]\d+)?\)|-?\d+(?:\.\d+)?)?/;
const RANGE = /(?:lim[a-zθ]|int-?[\d.]+)→-?(?:[\d.]+|inf|pi)/; // "lim x→2" and "∫ 0→2"
const NAME = new RegExp(Object.keys(FUNCTIONS).join("|"));
const drawRange = (range) => range.replace("lim", "lim ").replace("int", "∫ ").replace("inf", "∞").replace("pi", "π") + " ";

// lim(x,2,x^2) keeps its parts in one bracket. For the eyes, x→2 comes before it, and two points get a bracket each.
const forEyes = (text) => text.replace(/(lim|int)\((-?[a-zθ\d.]+),(-?(?:[\d.]+|inf|pi)),/g, "$1$2→$3(")
  .replace(/(dist|slope|mid)\((-?[\d.]+),(-?[\d.]+),(-?[\d.]+),/g, "$1($2,$3)($4,");

// On one line, for a message and for the letters on the floor: x²+5x+6
const flatMaths = (text) => forEyes(text).replace(new RegExp(`${RANGE.source}|${POWER.source}|${NAME.source}`, "g"),
  (piece) => (piece.includes("→") ? drawRange(piece) : piece[0] === "^" ? asPower(piece) : FUNCTIONS[piece]));
const writeMaths = ({ left, right, sign }) => `${flatMaths(left)} ${drawSign(sign)} ${flatMaths(right)}`;

function drawMaths(text) {
  const pieces = forEyes(text).match(new RegExp(`${RANGE.source}|${NAME.source}|${POWER.source}|\\d+(?:\\.\\d+)?%?|[a-zθ+\\-*/(),?]`, "g")) ?? [];
  let at = 0;

  function span(className, children) {
    const made = document.createElement("span");
    made.className = className;
    made.append(...children);
    return made;
  }

  // About how many letters wide it is, so the CSS can make a long equation small enough to fit.
  const widthOf = (parts) => parts.reduce((total, part) => total + (part.wide ?? part.length), 0);

  function fraction(top, bottom) {
    const made = span("fraction", [span("top", top), span("bottom", bottom)]);
    made.wide = Math.max(widthOf(top), widthOf(bottom)) * 0.82 + 0.8;
    return made;
  }

  function sum() {
    let parts = [];
    if (pieces[at] === "-") {
      at += 1;
      parts = ["−"];
    }
    parts = [...parts, ...product()];
    while (pieces[at] === "+" || pieces[at] === "-") {
      const sign = pieces[at] === "+" ? " + " : " − ";
      at += 1;
      parts = [...parts, sign, ...product()];
    }
    return parts;
  }

  function product() {
    let parts = value();
    while (at < pieces.length && !["+", "-", ")", ",", "or"].includes(pieces[at])) {
      if (pieces[at] === "/") {
        at += 1;
        const bottom = value();
        // The line of a fraction already groups, so the outer brackets are not needed.
        parts = [fraction(parts.inside ?? parts, bottom.inside ?? bottom)];
      } else if (pieces[at] === "*") {
        const sign = pieces[at - 1].endsWith("%") ? " of " : " × ";
        at += 1;
        parts = [...parts, sign, ...value()];
      } else {
        parts = [...parts, ...value()];
      }
    }
    return parts;
  }

  function value() {
    const piece = pieces[at];
    if (piece?.includes("→")) return at += 1, [drawRange(piece)];
    if (piece?.[0] === "^") return at += 1, [asPower(piece)];
    if (piece in FUNCTIONS) return at += 1, [FUNCTIONS[piece]];
    if (piece !== "(") return at += 1, [piece ?? ""];
    at += 1;
    let inside = sum();
    while (pieces[at] === ",") { // a point, such as (2, 3)
      at += 1;
      inside = [...inside, ", ", ...sum()];
    }
    at += 1;
    return Object.assign(["(", ...inside, ")"], { inside });
  }

  let parts = sum();
  while (pieces[at] === "or") { // x = 2 or 3
    at += 1;
    parts = [...parts, " or ", ...sum()];
  }
  const maths = span("maths", parts);
  maths.style.setProperty("--letters", widthOf(parts).toFixed(1));
  return maths;
}

// The same maths in words, for the two buttons of "did you mean...?". "(x+1)/2" and "x+1/2" must not sound alike.
function sayMaths(text) {
  const signs = { "+": " plus ", "-": " minus ", "*": " times ", "/": " by ", "(": " open bracket ", ")": " close bracket " };
  return text.replace(/([+-])([\da-z]+)\//g, ",$1$2/").replace(/\(([^()]*)\)\//g, "the whole of $1, by ").replace(/[-+*/()]/g, (sign) => signs[sign]).replace(/\s+/g, " ").trim();
}
