"""Questions and worked examples for 8th to 11th standard. Written by us, not copied from a textbook.

how: what to do, in words that make sense by ear. example: the steps of another question, each after the reason for it.
We say one step and wait for "next". questions: from easy to harder. tests/test_higher.py solves every one of them with our own checker.
"""

BANK = {
    "quadratic": {
        "how": "Write it as two brackets that multiply to zero. Then each bracket can be zero.",
        "example": [("", "x^2 - 9x + 20 = 0"), ("Find two numbers that multiply to 20 and add up to 9. They are 4 and 5.", "(x - 4)(x - 5) = 0"),
                    ("One of the brackets must be zero. So there are two answers.", "x = 4 or x = 5")],
        "questions": ["x^2 - 5x + 6 = 0", "x^2 = 49", "x^2 + 3x - 10 = 0"],
    },
    "two_equations": {
        "how": "Add or subtract the two equations, so that one letter goes away. Then put what you found into line 1.",
        "example": [("", "x + y = 10; x - y = 4"), ("Add the two equations. Plus y and minus y cancel.", "2x = 14"), ("Divide both sides by 2.", "x = 7"),
                    ("Put 7 in place of x in the first equation.", "y = 3")],
        "questions": ["x + y = 5; x - y = 1", "2x + y = 11; x - y = 1", "x + 2y = 10; 3x - 2y = 6"],
    },
    "powers": {
        "how": "Squared means a number times itself. Work out each power or root first, and then add or subtract.",
        "example": [("", "2^3 + 5^2 ="), ("2 cubed is 2 times 2 times 2. 5 squared is 5 times 5.", "8 + 25"), ("Now add them.", "33")],
        "questions": ["3^2 + 4^2 =", "sqrt(49) + 2^3 =", "10^2 - 6^2 ="],
    },
    "identities": {
        "how": "Multiply every part of the first bracket with every part of the second. Then join the parts that are alike.",
        "example": [("", "expand (x + 5)^2"), ("Squared means the bracket times itself. Multiply every part with every part.", "x^2 + 5x + 5x + 25"),
                    ("Join the two parts that have x.", "x^2 + 10x + 25")],
        "questions": ["expand (x + 2)^2", "expand (x + 3)(x - 3)", "expand (x - 4)^2"],
    },
    "factorising": {
        "how": "Look for two numbers. They multiply to the plain number at the end, and add up to the number with x.",
        "example": [("", "factorise x^2 + 8x + 15"), ("Which two numbers multiply to 15 and add up to 8? They are 3 and 5.", "(x + 3)(x + 5)")],
        "questions": ["factorise x^2 + 7x + 12", "factorise x^2 - 9", "factorise x^2 + 2x - 8"],
    },
    "inequality": {
        "how": "Work as you do with equals. But when you multiply or divide by a minus number, the sign in the middle turns around.",
        "example": [("", "5 - 2x < 11"), ("Take away 5 from both sides.", "-2x < 6"), ("Divide both sides by minus 2. That is a minus number, so the sign turns around.", "x > -3")],
        "questions": ["2x + 3 > 7", "3x - 4 <= 11", "10 - 3x >= 1"],
    },
    "trigonometry": {
        "how": "Work out the value of each angle first. Then add or multiply the values.",
        "example": [("", "sin 90 + cos 60 ="), ("Sin 90 is 1. Cos 60 is 1 by 2.", "1 + 1/2"), ("Now add them.", "3/2")],
        "questions": ["sin 30 + cos 60 =", "tan 45 + sin 30 =", "2 sin 30 + cos 0 ="],
    },
    "slope": {
        "how": "The slope says how far a line goes up for each step to the right. Divide the change in y by the change in x.",
        "example": [("", "slope (1, 1) (4, 7) ="), ("From the first point to the second, y goes up by 6, and x goes up by 3. Divide them.", "6/3"), ("Now work it out.", "2")],
        "questions": ["slope (1, 2) (3, 8) =", "slope (0, 1) (2, 5) =", "slope (1, 5) (3, 1) ="],
    },
    "distance": {
        "how": "Find how far apart the x numbers are, and the y numbers. Square both, add them, and take the square root.",
        "example": [("", "distance (0, 0) (6, 8) ="), ("The x numbers are 6 apart, and the y numbers are 8 apart. Square both and add them, under a square root.", "sqrt(36 + 64)"),
                    ("36 plus 64 is 100. Its square root is 10.", "10")],
        "questions": ["distance (1, 2) (4, 6) =", "distance (0, 0) (5, 12) =", "distance (2, 1) (10, 7) ="],
    },
    "midpoint": {
        "how": "The midpoint is halfway between two points. Add the two x numbers and halve them. Do the same with the two y numbers.",
        "example": [("", "midpoint (0, 4) (6, 10) ="), ("0 plus 6, halved, is 3. 4 plus 10, halved, is 7.", "(3, 7)")],
        "questions": ["midpoint (2, 4) (6, 10) =", "midpoint (1, 1) (5, 9) =", "midpoint (0, 3) (8, 5) ="],
    },
    "differentiation": {
        "how": "Bring the power down in front, and make the power one less. A plain number goes away.",
        "example": [("", "derivative x^4 + 3x"), ("For x to the power of 4, bring the 4 down in front, and make the power 3. For 3 x, only the 3 stays.", "4x^3 + 3")],
        "questions": ["derivative x^3", "derivative 3x^2 + 2x", "derivative 2x^3 - 5x + 7"],
    },
    "limits": {
        "how": "First put the number in place of x. If that gives zero by zero, make the fraction simpler first.",
        "example": [("", "limit x to 5 of (x^2 - 25)/(x - 5)"), ("With 5 in place of x, this is zero by zero. So factorise the top. One bracket cancels with the bottom.", "limit x to 5 of x + 5"),
                    ("Now put 5 in place of x.", "10")],
        "questions": ["limit x to 2 of x^2", "limit x to 3 of 2x + 1", "limit x to 2 of (x^2 - 4)/(x - 2)"],
    },
    "integration": {
        "how": "It is the reverse of differentiation. Make the power one more, and divide by the new power. Then add plus c.",
        "example": [("", "integral 6x^2"), ("The power 2 becomes 3. Divide 6 by 3. Then add plus c.", "2x^3 + c")],
        "questions": ["integral 2x", "integral 3x^2", "integral 4x + 5"],
    },
}

# How to turn a word problem into an equation. The first steps have no equation yet
STORIES = {
    "story": {
        "how": "Call the number x. Go through the story bit by bit, and say each bit in maths. The word, is, means equals.",
        "example": [("2 less than 5 times a number is 18.", ""), ("Call the number x. 5 times the number is 5 x.", ""), ("2 less than that is 5 x minus 2.", ""),
                    ("The word, is, means equals. So this is the equation.", "5x - 2 = 18")],
    },
    "story_of_two": {
        "how": "Call one of them x. Say the other one with x too. Then use the part of the story that joins them.",
        "example": [("A pen costs 10 rupees more than a pencil. Together they cost 30 rupees.", ""), ("Call the price of the pencil x. The pen costs 10 more, so it is x plus 10.", ""),
                    ("Together means, add them. They cost 30. So this is the equation.", "x + x + 10 = 30")],
    },
}

# What a maths word means, and the "why" that students ask most. The first that fits is said, so "why does the sign turn around" is before "inequality".
# Nothing here uses the numbers of a student's own question, so it never gives an answer away.
WORDS = [
    (r"why .*\b(?:two|2|both) .*\b(?:answers?|values?|solutions?|roots?)|why .*\b(?:plus or minus|plus and minus)",
     "A number and its minus have the same square, because minus times minus is plus. So an equation with a square can have two answers."),
    (r"why .*\b(?:sign|it) .*\b(?:turns?|flips?|reverses?)",
     "5 is greater than 2, but minus 5 is less than minus 2. So when you multiply or divide by a minus number, the sign in the middle turns around."),
    (r"why .*\b(?:divide|dividing|division|divided)\b.* zero", "Dividing asks, which number times this gives that? Any number times zero is zero. So nobody can divide by zero."),
    (r"\bplus c\b", "A plain number goes away in a derivative. So when you go back, you can't know which number was there. The c stands for it."),
    (r"\bquadratics?\b", "A quadratic equation has x squared in it, and no higher power. It can have two answers, one, or none."),
    (r"\b(?:simultaneous|two equations|2 equations|linear pair|pair of (?:linear )?equations)\b",
     "These are two equations with the same two letters. You look for the numbers that make both of them true."),
    (r"\b(?:factors?|factori[sz]e|factori[sz]ing|factori[sz]ation)\b", "Factors are what you multiply to get something. 3 and 4 are factors of 12. To factorise means to write it as parts that multiply, such as two brackets."),
    (r"\b(?:expand|expanding|expansion)\b", "To expand means to multiply out the brackets, until no brackets are left."),
    (r"\bidentit(?:y|ies)\b", "An identity is true for every number you put in. Most equations are true only for some numbers."),
    (r"\binequalit(?:y|ies)\b", "An inequality says that one side is greater or less than the other. Many numbers can fit it, not only one."),
    (r"\b(?:square roots?|roots?)\b", "A square root goes back from a square. 6 times 6 is 36, so the square root of 36 is 6."),
    (r"\b(?:cubed?|cubes)\b", "Cubed means a number times itself, and times itself again. 5 cubed is 5 times 5 times 5."),
    (r"\b(?:squared?|squares)\b", "Squared means a number times itself. 6 squared is 6 times 6."),
    (r"\b(?:powers?|exponents?|index|indices)\b", "A power says how many times you multiply a number by itself. 2 to the power of 4 is 2 times 2 times 2 times 2."),
    (r"\b(?:sin|sine)\b", "In a triangle with a right angle, sin is the side across from the angle, divided by the longest side."),
    (r"\b(?:cos|cosine)\b", "In a triangle with a right angle, cos is the side next to the angle, divided by the longest side."),
    (r"\b(?:tan|tangent)\b", "In a triangle with a right angle, tan is the side across from the angle, divided by the shorter side next to it."),
    (r"\b(?:trigonometry|trig)\b", "Trigonometry is about the angles and the sides of a triangle. If you know some of them, you can work out the others."),
    (r"\btheta\b", "Theta is a Greek letter. We often use it for an angle, just as we use x for a number."),
    (r"\bpi\b", "Pi is the distance around a circle, divided by the distance across it. It is a little more than 3."),
    (r"\b(?:slope|gradient)\b", "The slope says how steep a line is. It is how far the line goes up for each step to the right."),
    (r"\bmid ?points?\b", "The midpoint is the point halfway between two points."),
    (r"\bintercepts?\b", "An intercept is where a line crosses the x line or the y line of a graph."),
    (r"\bcoordinates?\b", "Coordinates are two numbers that say where a point is. The first says how far to the right. The second says how far up."),
    (r"\bgraphs?\b", "A graph is a line made of points. For each x, it shows how high y is."),
    (r"\blimits?\b", "A limit is the number that something gets closer and closer to."),
    (r"\b(?:derivatives?|differentiation|differentiate|d by d x|dy by dx)\b", "A derivative says how fast something changes. On a graph, it is the slope at each point."),
    (r"\b(?:integrals?|integration|integrate)\b", "An integral goes back from a derivative. It can also give the area under a graph."),
    (r"\bcalculus\b", "Calculus is about change. A derivative says how fast something changes. An integral adds up many small parts."),
]
