import { ChangeDetectionStrategy, Component, OnDestroy } from '@angular/core';
import { AsyncPipe } from '@angular/common';
import { TranslocoDirective, TranslocoService } from '@jsverse/transloco';
import { NgbModal } from '@ng-bootstrap/ng-bootstrap';
import { map, Observable } from 'rxjs';
import { CurrentGameService } from '../current-game.service';
import { decksDict, displayCardValue } from '../../model/deck';
import { Story } from '../../model/events';
import { copyTable } from '../stories-panel/clipboard';
import { ConfirmModalComponent } from '../../shared/confirm-modal/confirm-modal.component';
import { AgentAccessComponent } from '../agent-access/agent-access.component';

interface ResultRow {
  ref: string | null;
  url: string | null;
  name: string;
  display: string | number;
  votes: { player: string; display: string | number }[];
}

interface ResultsView {
  finishedAt: Date | null;
  stories: ResultRow[];
  notEstimated: Story[];
  total: number;
  /** Adding up t-shirt sizes makes no sense */
  showPoints: boolean;
}

/**
 * The results of a finished session, on the whole page instead of the table: the estimated stories with every
 * player's vote, the stories nobody estimated, and the deletion of the session
 */
@Component({
  standalone: true,
  selector: 'shpp-session-results',
  templateUrl: './session-results.component.html',
  styleUrl: './session-results.component.scss',
  changeDetection: ChangeDetectionStrategy.Eager,
  imports: [TranslocoDirective, AsyncPipe, AgentAccessComponent]
})
export class SessionResultsComponent implements OnDestroy {
  view$: Observable<ResultsView>;
  copyState: 'idle' | 'copied' | 'failed' = 'idle';

  private copyTimeout?: ReturnType<typeof setTimeout>;

  constructor(private currentGameService: CurrentGameService,
              private transloco: TranslocoService,
              private modalService: NgbModal) {
    this.view$ = currentGameService.gameInfo$.pipe(
      map((info) => {
        const deck = info ? decksDict[info.deck] : undefined;
        const display = (card: number) => (deck && displayCardValue(deck, card)) ?? card;
        return {
          finishedAt: info?.finishedAt ? new Date(info.finishedAt) : null,
          stories: (info?.history ?? []).map((entry) => ({
            ref: entry.ref ?? null,
            url: entry.url ?? null,
            name: entry.name,
            display: display(entry.estimate),
            votes: (entry.votes ?? []).map((vote) => ({ player: vote.player, display: display(vote.card) }))
          })),
          notEstimated: info?.backlog ?? [],
          total: info?.total ?? 0,
          showPoints: !!deck && !deck.textValues
        };
      })
    );
  }

  /** "2 Dec 2026, 15:30" in the language of the player */
  formatDate(date: Date): string {
    return date.toLocaleString(this.transloco.getActiveLang(), { dateStyle: 'medium', timeStyle: 'short' });
  }

  /** Copies the results as a table that can be pasted in a spreadsheet, a wiki page or a document */
  async copyAll(stories: ResultRow[]): Promise<void> {
    const t = (key: string, params?: Record<string, unknown>) => this.transloco.translate(`stories.${key}`, params);
    const withRefs = stories.some((story) => story.ref);
    const header = withRefs
      ? [t('refHeader'), t('storyHeader'), t('estimateHeader')]
      : [t('storyHeader'), t('estimateHeader')];
    const rows = stories.map((story, index) => {
      const row = [story.name || t('unnamed', { number: index + 1 }), String(story.display)];
      return withRefs ? [story.ref ?? '', ...row] : row;
    });
    const copied = await copyTable(header, rows);
    this.copyState = copied ? 'copied' : 'failed';
    clearTimeout(this.copyTimeout);
    this.copyTimeout = setTimeout(() => this.copyState = 'idle', 2000);
  }

  /** Asks for a confirmation in a popup, then deletes the session with its stories, for everybody */
  deleteSession(): void {
    const t = (key: string) => this.transloco.translate(`sessionResults.${key}`);
    const modalRef = this.modalService.open(ConfirmModalComponent, { ariaLabelledBy: 'confirm-modal-title' });
    Object.assign(modalRef.componentInstance as ConfirmModalComponent, {
      title: t('deleteTitle'),
      message: t('deleteMessage'),
      confirmLabel: t('delete')
    });
    modalRef.result.then(
      (confirmed) => confirmed && this.currentGameService.deleteGame(),
      () => undefined // dismissed
    );
  }

  ngOnDestroy(): void {
    clearTimeout(this.copyTimeout);
  }
}
