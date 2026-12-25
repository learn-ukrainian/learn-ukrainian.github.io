import { pluralizeUk } from '../../lib/i18n/plural';
import { section as lives } from '../bio/section';
import { section as history } from '../history/section';
import type { Kind, Story } from './stories';

const words: Record<Kind, [string, string, string]> = {
  life: ['життєпис', 'життєписи', 'життєписів'],
  event: ['подія', 'події', 'подій'],
};
export const counted = (n: number, kind: Kind) => n + ' ' + pluralizeUk(n, words[kind]);

export const sections: Record<Kind, { name: string; href: string; line: string }> = {
  life: { ...lives, line: 'Люди, які творили історію України.' },
  event: { ...history, line: 'Події, місця та люди від кам’яних знарядь до сьогодні.' },
};

/** The stories a newcomer is offered, in this order. `why` replaces the line of the announcement. */
export const begin: Record<Kind, { slug: string; why?: string }[]> = {
  life: [{ slug: 'danylo-romanovych' }],
  event: [
    {
      slug: 'trypillia',
      why: 'Велетенське трипільське поселення, якому майже шість тисяч років. Хто в ньому жив, ми не знаємо.',
    },
    {
      slug: 'sofia-walls',
      why: 'Імена, молитви й навіть сварки, які люди видряпали на стінах київського собору за часів Русі.',
    },
  ],
};

/** Those of them that are among the published stories, or else the first published one. */
export function offered(published: Story[], kind: Kind): Story[] {
  const chosen = begin[kind].flatMap(({ slug, why }) =>
    published
      .filter((story) => story.slug === slug)
      .map((story) => ({ ...story, line: why ?? story.line })),
  );
  return chosen.length ? chosen : published.slice(0, 1);
}
