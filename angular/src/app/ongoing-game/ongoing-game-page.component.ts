import { Component, OnDestroy, ChangeDetectionStrategy } from '@angular/core';
import { Title } from '@angular/platform-browser';
import { TranslocoService } from '@jsverse/transloco';
import { Subscription, switchMap } from 'rxjs';
import { CurrentGameService } from './current-game.service';
import { CardPickerComponent } from './card-picker/card-picker.component';
import { TurnSummaryComponent } from './turn-summary/turn-summary.component';

import { CardTableComponent } from './card-table/card-table.component';
import { StoriesPanelComponent } from './stories-panel/stories-panel.component';
import { CurrentStoryComponent } from './current-story/current-story.component';
import { AgentAccessComponent } from './agent-access/agent-access.component';
import { SessionResultsComponent } from './session-results/session-results.component';
import { NavPlayerInfoComponent } from '../navigation-bar/player-info/nav-player-info.component';
import { NavGameInfoComponent } from '../navigation-bar/game-info/nav-game-info.component';
import { NavGameNameComponent } from '../navigation-bar/game-name/nav-game-name.component';
import { ContainerComponent } from '../shared/container/container.component';

@Component({
    selector: 'shpp-ongoing-game-page',
    templateUrl: './ongoing-game-page.component.html',
    styleUrls: ['./ongoing-game-page.component.scss'],
    standalone: true,
    changeDetection: ChangeDetectionStrategy.Eager,
    imports: [
    ContainerComponent,
    NavGameNameComponent,
    NavGameInfoComponent,
    StoriesPanelComponent,
    AgentAccessComponent,
    NavPlayerInfoComponent,
    CardTableComponent,
    CurrentStoryComponent,
    TurnSummaryComponent,
    CardPickerComponent,
    SessionResultsComponent
]
})
export default class OngoingGamePageComponent implements OnDestroy {
  private gameInfoSubscription: Subscription;
  private revealedSubscription: Subscription;
  private finishedSubscription: Subscription;

  showSummary = false;
  finished = false;

  constructor(private currentGameService: CurrentGameService,
              private titleService: Title,
              private transloco: TranslocoService) {
    this.gameInfoSubscription = this.currentGameService.gameInfo$
    .pipe(
      switchMap((gameInfo) => this.transloco.selectTranslate('ongoingGame.page-title', { gameName: gameInfo?.name })))
    .subscribe((translatedPageTitle) => this.titleService.setTitle(translatedPageTitle));
    this.revealedSubscription = this.currentGameService.revealed$.subscribe((revealed) => this.showSummary = revealed);
    this.finishedSubscription = this.currentGameService.finished$.subscribe((finished) => this.finished = finished);
  }

  ngOnDestroy(): void {
    this.gameInfoSubscription.unsubscribe();
    this.revealedSubscription.unsubscribe();
    this.finishedSubscription.unsubscribe();
    this.currentGameService.leave();
  }

}
