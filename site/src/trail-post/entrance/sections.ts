import { pluralizeUk } from '../../lib/i18n/plural';
import { section as lives } from '../bio/section';
import type { Kind } from './stories';

const words: Record<Kind, [string, string, string]> = {
  life: ['життєпис', 'життєписи', 'життєписів'],
  event: ['подія', 'події', 'подій'],
};
export const counted = (n: number, kind: Kind) => n + ' ' + pluralizeUk(n, words[kind]);

export const sections: Record<Kind, { name: string; href: string; line: string }> = {
  life: { ...lives, line: 'Люди, які творили історію України.' },
  event: { name: 'Історія', href: '/hist/', line: 'Події, з яких складається історія України.' },
};

/** The story a newcomer is offered first. Until it is published, the first one in order. */
export const begin: Record<Kind, string> = { life: 'danylo-romanovych', event: 'sofia' };
