import type { Sign } from '../pictures';

export interface Question {
  prompt?: string;
  sign?: Sign;
  handwriting?: string;
  listen?: boolean;
  pictures?: boolean;
  choices: string[];
  answer: number;
  result: string;
  feedback: string;
  recording?: string;
}

export const pictures: Question[] = [
  { listen: true, pictures: true, recording: 'таксі́',
    choices: ['A cup of coffee', 'A taxi', 'A theatre'], answer: 1, result: 'таксі́ — taxi',
    feedback: 'The end of **таксі́** stands out more than the beginning.' },
  { listen: true, pictures: true, recording: 'метро́',
    choices: ['A restaurant', 'A theatre', 'A metro train'], answer: 2, result: 'метро́ — metro',
    feedback: 'The strong, clear sound at the end of **метро́** belongs to the word for the underground railway.' },
  { listen: true, pictures: true, recording: 'теа́тр',
    choices: ['A theatre', 'A cup of coffee', 'A restaurant'], answer: 0, result: 'теа́тр — theatre',
    feedback: 'English *theatre* begins with *th*. In **теа́тр** there’s a crisp **т** at the beginning and another just before the final **р**.' },
  { listen: true, pictures: true, recording: 'рестора́н',
    choices: ['A metro train', 'A restaurant', 'A taxi'], answer: 1, result: 'рестора́н — restaurant',
    feedback: 'The last part of **рестора́н** is much clearer than the ending of English *restaurant* in many accents.' },
  { listen: true, pictures: true, recording: 'ка́ва',
    choices: ['A taxi', 'A theatre', 'A cup of coffee'], answer: 2, result: 'ка́ва — coffee',
    feedback: 'The first part of **ка́ва** stands out, just as it does in English *coffee*.' },
];

export const signs: Question[] = [
  { sign: 'metro', recording: 'метро́',
    choices: ['A theatre', 'A taxi', 'The metro'], answer: 2, result: 'метро́ — metro',
    feedback: 'The big green **М** at the station entrance is the beginning of this sign.' },
  { sign: 'cafe', recording: 'ка́ва',
    choices: ['Coffee', 'The metro', 'A restaurant'], answer: 0, result: 'ка́ва — coffee',
    feedback: 'The short sign in the café window has two letters **А**, in second and fourth place.' },
  { sign: 'restaurant', recording: 'рестора́н',
    choices: ['Coffee', 'A restaurant', 'A theatre'], answer: 1, result: 'рестора́н — restaurant',
    feedback: 'The restaurant sign starts with **Р** and has another **Р** just before **А**.' },
  { sign: 'taxi', recording: 'таксі́',
    choices: ['The metro', 'A theatre', 'A taxi'], answer: 2, result: 'таксі́ — taxi',
    feedback: 'The sign on the roof of the car starts with three familiar shapes in a row, **Т**, **А** and **К**.' },
  { sign: 'theatre', recording: 'теа́тр',
    choices: ['A theatre', 'A taxi', 'Coffee'], answer: 0, result: 'теа́тр — theatre',
    feedback: 'The first and fourth letters on the theatre sign are both **Т**.' },
];

export const printed: Question[] = [
  { prompt: 'тут', recording: 'тут',
    choices: ['Yes', 'Here', 'Dad'], answer: 1, result: 'тут — here',
    feedback: 'The two **т** sounds come on either side of **у**.' },
  { prompt: 'ма́ма', recording: 'ма́ма',
    choices: ['Mum', 'Dad', 'Here'], answer: 0, result: 'ма́ма — mum',
    feedback: 'The same pair of sounds comes twice, with the first pair a little stronger.' },
  { prompt: 'так', recording: 'так',
    choices: ['Here', 'Mum', 'Yes'], answer: 2, result: 'так — yes',
    feedback: 'The final **к** makes the ending quite different from the one in **тут**.' },
  { prompt: 'та́то', recording: 'та́то',
    choices: ['Yes', 'Dad', 'Mum'], answer: 1, result: 'та́то — dad',
    feedback: 'The first **т** is followed by **а**, and the second by **о**.' },
];

export const writtenLetters: Question[] = [
  { handwriting: 'т',
    choices: ['м', 'т', 'к'], answer: 1, result: 'т',
    feedback: 'The two arches give handwritten **т** the appearance of an English handwritten *m*.' },
  { handwriting: 'а',
    choices: ['о', 'у', 'а'], answer: 2, result: 'а',
    feedback: 'The stroke down the right side distinguishes **а** from **о**.' },
  { handwriting: 'у',
    choices: ['у', 'м', 'а'], answer: 0, result: 'у',
    feedback: 'The loop of **у** comes back up from below the line.' },
  { handwriting: 'м',
    choices: ['т', 'м', 'к'], answer: 1, result: 'м',
    feedback: 'The two points of **м** are sharp, whereas the arches of **т** are rounded.' },
  { handwriting: 'к',
    choices: ['к', 'а', 'т'], answer: 0, result: 'к',
    feedback: 'The first stroke of small **к** is just as short as the other small letters.' },
  { handwriting: 'о',
    choices: ['у', 'а', 'о'], answer: 2, result: 'о',
    feedback: 'A single oval is enough for the whole letter **о**.' },
];

export const writtenWords: Question[] = [
  { handwriting: 'мама', recording: 'ма́ма',
    choices: ['та́то', 'ма́ма', 'так'], answer: 1, result: 'ма́ма',
    feedback: 'Each pointed **м** is followed by a small **а**.' },
  { handwriting: 'тато', recording: 'та́то',
    choices: ['ма́ма', 'тут', 'та́то'], answer: 2, result: 'та́то',
    feedback: 'The first and third letters have the arches of **т**, and the last letter is **о**.' },
  { handwriting: 'тут', recording: 'тут',
    choices: ['тут', 'так', 'та́то'], answer: 0, result: 'тут',
    feedback: 'The loop of **у** falls between two identical letters **т**.' },
  { handwriting: 'так', recording: 'так',
    choices: ['тут', 'так', 'ма́ма'], answer: 1, result: 'так',
    feedback: 'The oval in the middle belongs to **а**, and the two arms at the end belong to **к**.' },
];

export const names: Question[] = [
  { listen: true, recording: 'Мене́ зва́ти Оле́на.',
    choices: ['Ivan', 'Olena'], answer: 1, result: 'Olena · Мене́ зва́ти Оле́на.',
    feedback: 'The first two words mean “My name is”. Olena’s name comes at the very end of her introduction.' },
  { listen: true, recording: 'Мене́ зва́ти Іва́н.',
    choices: ['Ivan', 'Olena'], answer: 0, result: 'Ivan · Мене́ зва́ти Іва́н.',
    feedback: 'Ivan’s introduction begins with the same words as Olena’s and ends with his own name.' },
];

export const check: Question[] = [
  { prompt: 'Which word means “dad”?', recording: 'та́то',
    choices: ['ма́ма', 'та́то', 'тут'], answer: 1, result: 'та́то — dad',
    feedback: 'The final **о** distinguishes **та́то** from **ма́ма**, which ends in **а**.' },
  { prompt: 'Which letter has the sound of *oo* in *moon*?', recording: 'тут',
    choices: ['О', 'А', 'У'], answer: 2, result: 'У у',
    feedback: 'This is the sound in the middle of **тут**.' },
  { prompt: 'What does the sign mean?', sign: 'cafe', recording: 'ка́ва',
    choices: ['Coffee', 'Theatre', 'Taxi'], answer: 0, result: 'ка́ва — coffee',
    feedback: 'The four letters belong to the sign above the steaming cup in the café window.' },
  { prompt: 'Which word is written here?', handwriting: 'тут', recording: 'тут',
    choices: ['так', 'тут', 'ма́ма'], answer: 1, result: 'тут — here',
    feedback: 'The loop below the line belongs to **у**, between the two handwritten letters **т**.' },
  { prompt: 'What does the recording mean?', listen: true, recording: 'Приві́т!',
    choices: ['Yes!', 'Here!', 'Hi!'], answer: 2, result: 'Приві́т! — Hi!',
    feedback: 'The recording is the familiar greeting between friends.' },
];

export const hunts = [
  { cue: 'The *m* in *milk*', row: 'А м Т М у м К', target: 'м', recording: 'ма́ма',
    feedback: 'The middle of a printed **м** comes down to a point, just as it does in capital **М**.' },
  { cue: 'A short, rounded *aw* as in *saw* in some accents', row: 'О т о К а М О', target: 'о', recording: 'та́то',
    feedback: 'Both sizes of **о** make a complete circle, like the last letter of **та́то**.' },
  { cue: 'The *k* in *king*', row: 'у К к т О к А', target: 'к', recording: 'так',
    feedback: 'The two arms on the right belong to **к**, the last sound of **так**.' },
  { cue: 'The *a* in *father*', row: 'а Т М А к о а', target: 'а', recording: 'ма́ма',
    feedback: 'Printed **А** and **а** look just like the English pair. Both have the sound of **а** in **ма́ма**.' },
  { cue: 'The *oo* in *moon*', row: 'К а У у м У Т', target: 'у', recording: 'тут',
    feedback: 'The tail of small **у** goes below the line in the middle of **тут**.' },
  { cue: 'The *t* in *top*', row: 'т М а Т т К о', target: 'т', recording: 'та́то',
    feedback: 'The bar across the top belongs to both sizes of printed **т**.' },
];
