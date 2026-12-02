import { ChangeDetectionStrategy, Component, inject, Input } from '@angular/core';
import { NgbActiveModal } from '@ng-bootstrap/ng-bootstrap';
import { TranslocoDirective } from '@jsverse/transloco';

/** A popup asking to confirm a dangerous action. Closes with true when the player confirms. */
@Component({
  selector: 'shpp-confirm-modal',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.Eager,
  imports: [TranslocoDirective],
  template: `
    <div class="modal-header">
      <h4 class="modal-title" id="confirm-modal-title">{{ title }}</h4>
      <button *transloco="let b; read 'buttons'" type="button" class="btn-close" [attr.aria-label]="b('close')"
              (click)="activeModal.dismiss()"></button>
    </div>
    <div class="modal-body">
      <p class="mb-0">{{ message }}</p>
    </div>
    <div class="modal-footer" *transloco="let b; read 'buttons'">
      <button type="button" class="btn btn-outline-secondary" (click)="activeModal.dismiss()" ngbAutofocus>{{ b('cancel') }}</button>
      <button type="button" class="btn btn-danger" (click)="activeModal.close(true)">{{ confirmLabel }}</button>
    </div>
  `
})
export class ConfirmModalComponent {
  activeModal = inject(NgbActiveModal);

  @Input() title = '';
  @Input() message = '';
  @Input() confirmLabel = '';
}
