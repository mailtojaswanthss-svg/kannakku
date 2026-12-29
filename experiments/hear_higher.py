"""Does Saaras hear the maths of class 8 to 11? Bulbul says each sentence, Saaras writes it down, and our own reader reads that.

It is one clear computer voice, so it says nothing about people or noise. It uses a few rupees of credits.
Run it from the main folder:  python -m experiments.hear_higher
Word problems and graphs:     python -m experiments.hear_higher stories
"""

import sys
from concurrent.futures import ThreadPoolExecutor

from dotenv import load_dotenv

from kannakku import sarvam
from kannakku.notebook import empty, take_turn
from kannakku.stories import names_in, read

SAID = """\
3 squared plus 4 squared equals 25
2 to the power of 5 equals 32
square root of 49 equals 7
x squared minus 5 x plus 6 equals 0
x squared equals 49
open bracket x minus 2 close bracket, open bracket x minus 3 close bracket equals 0
x equals 2 or x equals 3
x plus y equals 5
2 x minus y equals 4
y equals 2 x plus 1
y equals 2
slope equals 2
distance from 1 comma 2 to 4 comma 6
slope from 1 comma 2 to 3 comma 8
expand open bracket x plus 2 close bracket whole squared
expand x plus 2 whole squared
factorise x squared plus 5 x plus 6
2 x plus 3 is greater than 7
x is less than or equal to 4
sin 30 equals 1 by 2
sin squared theta plus cos squared theta equals 1
limit as x tends to 2 of x squared
derivative of x cubed
derivative of x cubed equals 3 x squared
d by d x of x squared equals 2 x
integral of 2 x
integral of 2 x equals x squared plus c
x square minus 5 x plus 6 is equal to zero
x square is equal to 81
x is equal to 9 or minus 9
x is 2 or 3
new question, x plus 2 y equals 10
3 x minus 2 y is equal to 6
root 81 is 9
4 cube equals 64
factorise x square plus 7 x plus 12
expand x minus 3 whole square
5 x minus 2 is less than 13
x is greater than or equal to minus 3
cos 60 is half
tan 45 equals 1
differentiate x square plus 3 x
integrate 3 x square
find the slope from 1 comma 2 to 3 comma 8
midpoint of 2 comma 4 and 6 comma 10
the limit as x goes to 3 of 2 x plus 1
solve x square minus 9 equals 0
give me a quadratic question
teach me calculus
read my homework
am I done"""

STORIES = """\
five more than twice a number is 15
seven less than a number is thirteen
when 4 is subtracted from a number, the result is 9
one third of a number is 9
twice the sum of a number and 5 is 16
twice a number is 9 more than the number
think of a number, double it, then add 7. the answer is 21
the sum of two numbers is 20 and their difference is 4
Ravi is 5 years older than Meena, and together they are 25
Sita has 3 fewer mangoes than Gita. together they have 21 mangoes
a father is 3 times as old as his son. the sum of their ages is 48
the sum of three consecutive numbers is 33
5 pens cost 60 rupees. how much does one pen cost
the perimeter of a square is 36 centimeters. find its side
give me a word problem
play the graph of x squared
play the graph of x squared minus 4
how does the graph of y equals 2 x plus 1 look
play the graph of sin x
graph of minus 3 x plus 6"""


def understood(sentence: str) -> tuple:
    if values := read(sentence):
        return values, names_in(sentence)
    turn = take_turn(sentence, empty())
    return turn["action"], [line["meaning"] for line in turn["notebook"]["lines"]], [part["text"] for part in turn["say"]]


def hear(sentence: str) -> tuple[bool, str]:
    heard = sarvam.transcribe_clip(sarvam.speak(sentence, "en-IN"), "en-IN")["transcript"]
    return understood(heard) == understood(sentence), heard


if __name__ == "__main__":
    load_dotenv()
    sentences = (STORIES if "stories" in sys.argv else SAID).splitlines()
    with ThreadPoolExecutor(4) as pool:
        results = [*pool.map(hear, sentences)]
    for sentence, (right, heard) in zip(sentences, results):
        if not right:
            print(f"Said: {sentence}\nHeard: {heard}")
    print(f"{sum(right for right, _ in results)} of {len(sentences)} heard and read right")
