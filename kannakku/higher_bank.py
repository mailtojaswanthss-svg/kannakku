"""Questions and worked examples for 8th to 11th standard. Written by us, not copied from a textbook.

how: what to do, in words that make sense by ear. example: a full solution of another question. questions: from easy to harder.
tests/test_higher.py solves every one of them with our own checker.
"""

BANK = {
    "quadratic": {
        "how": "Write it as two brackets that multiply to zero. Then each bracket can be zero.",
        "example": ["x^2 - 9x + 20 = 0", "(x - 4)(x - 5) = 0", "x = 4 or x = 5"],
        "questions": ["x^2 - 5x + 6 = 0", "x^2 = 49", "x^2 + 3x - 10 = 0"],
    },
    "two_equations": {
        "how": "Add or subtract the two equations, so that one letter goes away. Then put what you found into line 1.",
        "example": ["x + y = 10", "x - y = 4", "2x = 14", "x = 7", "y = 3"],
        "questions": ["x + y = 5; x - y = 1", "2x + y = 11; x - y = 1", "x + 2y = 10; 3x - 2y = 6"],
    },
    "powers": {
        "how": "Squared means a number times itself. Work out each power or root first, and then add or subtract.",
        "example": ["2^3 + 5^2 =", "8 + 25", "33"],
        "questions": ["3^2 + 4^2 =", "sqrt(49) + 2^3 =", "10^2 - 6^2 ="],
    },
    "identities": {
        "how": "Multiply every part of the first bracket with every part of the second. Then join the parts that are alike.",
        "example": ["expand (x + 5)^2", "x^2 + 5x + 5x + 25", "x^2 + 10x + 25"],
        "questions": ["expand (x + 2)^2", "expand (x + 3)(x - 3)", "factorise x^2 + 7x + 12"],
    },
    "inequality": {
        "how": "Work as you do with equals. But when you multiply or divide by a minus number, the sign in the middle turns around.",
        "example": ["5 - 2x < 11", "-2x < 6", "x > -3"],
        "questions": ["2x + 3 > 7", "3x - 4 <= 11", "10 - 3x >= 1"],
    },
    "trigonometry": {
        "how": "Work out the value of each angle first. Then add or multiply the values.",
        "example": ["sin 90 + cos 60 =", "1 + 1/2", "3/2"],
        "questions": ["sin 30 + cos 60 =", "tan 45 + sin 30 =", "2 sin 30 + cos 0 ="],
    },
    "lines": {
        "how": "For the distance, find how far apart the x numbers are, and the y numbers. Square both, add them, and take the square root. "
               "For the slope, divide the change in y by the change in x.",
        "example": ["distance (0, 0) (6, 8) =", "sqrt(36 + 64)", "10"],
        "questions": ["distance (1, 2) (4, 6) =", "slope (1, 2) (3, 8) =", "midpoint (2, 4) (6, 10) ="],
    },
    "differentiation": {
        "how": "Bring the power down in front, and make the power one less. A plain number goes away.",
        "example": ["derivative x^4 + 3x", "4x^3 + 3"],
        "questions": ["derivative x^3", "derivative 3x^2 + 2x", "derivative 2x^3 - 5x + 7"],
    },
    "limits": {
        "how": "First put the number in place of x. If that gives zero by zero, make the fraction simpler first.",
        "example": ["limit x to 5 of (x^2 - 25)/(x - 5)", "limit x to 5 of x + 5", "10"],
        "questions": ["limit x to 2 of x^2", "limit x to 3 of 2x + 1", "limit x to 2 of (x^2 - 4)/(x - 2)"],
    },
    "integration": {
        "how": "It is the reverse of differentiation. Make the power one more, and divide by the new power. Then add plus c.",
        "example": ["integral 6x^2", "2x^3 + c"],
        "questions": ["integral 2x", "integral 3x^2", "integral 4x + 5"],
    },
}
