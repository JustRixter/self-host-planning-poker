import { ChangeDetectionStrategy, Component, inject, Input } from '@angular/core';
import { NgbActiveModal } from '@ng-bootstrap/ng-bootstrap';
import { TranslocoDirective } from '@jsverse/transloco';

/**
 * Asks to confirm the end of the session, with what it leaves behind: the estimated stories and the ones of the backlog
 * nobody estimated. Closes with true when the player confirms.
 */
@Component({
  selector: 'shpp-finish-session-modal',
  standalone: true,
  templateUrl: './finish-session-modal.component.html',
  changeDetection: ChangeDetectionStrategy.Eager,
  imports: [TranslocoDirective]
})
export class FinishSessionModalComponent {
  activeModal = inject(NgbActiveModal);

  @Input() estimatedCount = 0;
  @Input() total = 0;
  /** Adding up t-shirt sizes makes no sense */
  @Input() showPoints = false;
  @Input() backlogCount = 0;
  /** AI agents are let in: they can be waiting for the end of the session */
  @Input() agentAccess = false;
}
