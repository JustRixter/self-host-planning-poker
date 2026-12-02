import { Component, OnDestroy, ChangeDetectionStrategy } from '@angular/core';
import { CardValue, Deck } from '../../model/deck';
import { Subscription } from 'rxjs';
import { CurrentGameService } from '../current-game.service';
import { UserInformationService } from '../../shared/user-info/user-information.service';
import { PickableCardComponent } from './card/pickable-card.component';


@Component({
    selector: 'shpp-card-picker',
    templateUrl: './card-picker.component.html',
    standalone: true,
    changeDetection: ChangeDetectionStrategy.Eager,
    imports: [PickableCardComponent]
})
export class CardPickerComponent implements OnDestroy {
  deck?: Deck
  selectedCard?: CardValue;
  isSpectator = false;
  isGameRevealed = false;
  /** The session is finished: nobody votes anymore */
  isFinished = false;

  private deckSubscription: Subscription;
  private newGameSubscription: Subscription;
  private spectatorSubscription: Subscription;
  private gameRevealedSubscription: Subscription;
  private finishedSubscription: Subscription;

  constructor(private currentGame: CurrentGameService,
              private userInfoService: UserInformationService) {
    this.deckSubscription = currentGame.deck$
    .subscribe((deck) => {
      this.deck = deck;
      this.selectedCard = undefined;
    });

    this.newGameSubscription = this.currentGame.newGame$
    .subscribe(() => this.selectedCard = undefined);

    this.spectatorSubscription = this.userInfoService.spectatorObservable()
    .subscribe((spectator: boolean) => {
      this.isSpectator = spectator;
      if (spectator) {
        this.selectedCard = undefined;
      }
    });

    this.gameRevealedSubscription = this.currentGame.revealed$
    .subscribe((revealed: boolean) => this.isGameRevealed = revealed);

    this.finishedSubscription = this.currentGame.finished$
    .subscribe((finished: boolean) => {
      this.isFinished = finished;
      if (finished) {
        this.selectedCard = undefined;
      }
    });
  }

  selectCard(card: CardValue): void {
    if (this.isSpectator || this.isGameRevealed || this.isFinished) {
      return;
    }
    if (this.selectedCard !== card) {
      this.selectedCard = card;
      this.currentGame.pickCard(card.value);
    } else {
      this.selectedCard = undefined;
      this.currentGame.pickCard(null);
    }
  }

  ngOnDestroy(): void {
    this.deckSubscription.unsubscribe();
    this.newGameSubscription.unsubscribe();
    this.spectatorSubscription.unsubscribe();
    this.gameRevealedSubscription.unsubscribe();
    this.finishedSubscription.unsubscribe();
  }

}
