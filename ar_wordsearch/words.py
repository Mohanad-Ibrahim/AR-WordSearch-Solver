from dataclasses import dataclass
from .geometry import DIRECTIONS


@dataclass(frozen=True)
class Match:
    path: tuple
    direction: tuple
    uncertain: bool = False

    @property
    def start(self):
        return self.path[0]

    @property
    def end(self):
        return self.path[-1]


# Academic reference:
# Not in the supplied labs.
# Outside the labs: plain string comparison over the neighbour map.
# Assignment: T3, "Search Engine" page 4 and "Tolerant Search" page 5
# Purpose: try every start cell in eight directions, then allow one or two doubtful letters.
def search(cells: dict, words, tolerant=True) -> dict[str,list[Match]]:
    result = {}
    for word in words:
        exact, possible = {}, {}
        limit = (1 + (len(word)>=9)) if tolerant and len(word)>=4 else 0
        for start, first in cells.items():
            if first.letter != word[0] and (not limit or first.confidence >= .55):
                continue
            for direction in DIRECTIONS:
                pos, path, changes, total = start, [], 0, 0.
                for ch in word:
                    if pos is None:
                        break
                    cell = cells[pos]
                    if ch != cell.letter:
                        changes += 1
                        alt = dict(cell.top[1:]).get(ch,0.)
                        if (changes>limit or cell.confidence>=.55 or alt<.72
                                or cell.top[0][1]-alt>.055):
                            break
                        total += alt
                    else:
                        total += cell.top[0][1] if cell.top else 1.
                    path.append(pos)
                    pos = cell.neighbors.get(direction)
                else:
                    key = min(tuple(path),tuple(reversed(path)))
                    if changes and total/len(word)<.82:
                        continue
                    dest = possible if changes else exact
                    dest.setdefault(key,Match(tuple(path),direction,bool(changes)))
        result[word] = list((exact or possible).values())
    return result