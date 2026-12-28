
import { defineStore } from 'pinia'
import { ref } from 'vue'

interface PaymentItem {
  productId: number
  productName: string
  thumbnailUrl: string | null
  color: string
  size: string
  unitPrice: number
  quantity: number
  lineTotal: number
}

interface PaymentDraft {
  ownerId: number
  cartItemIds: number[]
  directItems: { optionId: number; quantity: number }[]
  receiverName: string
  phone: string
  address: string
  memo: string
  items: PaymentItem[]
  totalPrice: number
}

export const useCheckoutStore = defineStore(
  'checkout',
  () => {
    const draft = ref<PaymentDraft | null>(null)

    function setDraft(data: PaymentDraft) {
      draft.value = data
    }

    function clearDraft() {
      draft.value = null
    }

    return {
      draft,
      setDraft,
      clearDraft,
    }
  }
)
