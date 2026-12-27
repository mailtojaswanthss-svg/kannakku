// Draws stored maths the way a textbook prints it: "(x+1)/2" becomes a real fraction.
// The text comes from our own parser on the server, so it only has numbers, one letter and + - * / ( ) %.
// Screen readers never get this. They get the words Kannakku says.

function drawMaths(text) {
  const pieces = text.match(/\d+(?:\.\d+)?%?|[a-z+\-*/()]/g) ?? [];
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
    while (at < pieces.length && !"+-)".includes(pieces[at])) {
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
    if (pieces[at] !== "(") return [pieces[at++]];
    at += 1;
    const inside = sum();
    at += 1;
    return Object.assign(["(", ...inside, ")"], { inside });
  }

  const parts = sum();
  const maths = span("maths", parts);
  maths.style.setProperty("--letters", widthOf(parts).toFixed(1));
  return maths;
}

// The same maths in words, for the two buttons of "did you mean...?". "(x+1)/2" and "x+1/2" must not sound alike.
function sayMaths(text) {
  const signs = { "+": " plus ", "-": " minus ", "*": " times ", "/": " by ", "(": " open bracket ", ")": " close bracket " };
  return text.replace(/([+-])([\da-z]+)\//g, ",$1$2/").replace(/\(([^()]*)\)\//g, "the whole of $1, by ").replace(/[-+*/()]/g, (sign) => signs[sign]).replace(/\s+/g, " ").trim();
}
