// Writes web addresses so that a chat app does not turn them into links someone could tap by mistake:
// "https://amazon-jobs-india.xyz/pay" becomes "amazon-jobs-india[.]xyz/pay".
export function makeUntappable(text) {
  return text.replace(/\S+/g, (word) => {
    if (/https?:\/\//i.test(word)) {
      // Every dot inside the address, because a number address such as 10.20.30.40 can be tapped too.
      return word.replace(/https?:\/\//gi, "").replace(/\.(?=[\p{L}\p{N}])/gu, "[.]");
    }
    // Leaves "Rs.500" and "4.5 lakh" alone.
    return word.replace(/(?<=[\p{L}\p{N}-])\.(?=\p{L}{2})/gu, "[.]");
  });
}
