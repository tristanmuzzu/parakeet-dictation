# Could Parakeet become a paid product?

Assessment researched 7 September 2026. This is a product hypothesis, not a
revenue forecast. No sales, licensing or pricing changes have been applied.

## The opportunity

Sell dependable desktop dictation for people who spend their day in coding
tools: straightforward Linux installation, reliable hotkeys and paste, visible
recording levels, recovery of incomplete results, useful vocabulary controls,
and support. The strength would be the complete experience and its reliability,
not exclusive access to the speech model.

The category already has strong alternatives:

| Product | Current offer | Implication |
|---|---|---|
| [Wispr Flow](https://wisprflow.ai/pricing) | Pro $15/user/month, or $12/month billed annually; its page lists Mac, Windows, iOS and Android | Buyers pay for convenient dictation; the listed platforms leave a Linux-specific opening, without proving its size |
| [Superwhisper](https://superwhisper.com/docs/get-started/sw-pro) | Pro $8.49/month, $84.99/year, or $249.99 lifetime; local models and custom modes included | Local inference can be part of a paid product, but is not unique |
| [Handy](https://handy.computer/) | Free, open source, local dictation | “Offline and unlimited” alone is insufficient differentiation |

Recommendation: start narrowly with Linux developers dictating into coding
assistants, text editors and terminals. Support one tested desktop environment
well before promising all distributions and compositors. Windows can remain a
supported source path while packaged Windows parity is verified separately.

## What to sell first

A €39–59 founder package is worth testing: a supported installer, the current
major version, 12 months of updates, and clearly bounded support. Keep the
installed version usable afterward. Avoid unlimited lifetime support promises.
This is a proposed experiment, not a price inferred from competitor sales.

Preserve the free MIT source and the project's existing “free” commitment. Paid
convenience, distribution and support are understandable. A future team product
could add managed deployment and shared dictionaries if real buyers ask for it.
Do not add subscriptions, accounts or a cloud dependency merely to create a
paywall around an offline tool.

## Commercial permission and release work

The repository's [MIT license](../LICENSE) explicitly permits selling copies,
subject to retaining its notices. Existing published MIT code also remains
available for others to use and redistribute under those terms.

The [NVIDIA model card](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3) states
commercial/non-commercial use is supported. The [ONNX conversion actually used
here](https://huggingface.co/istupakov/parakeet-tdt-0.6b-v3-onnx) is labeled CC BY
4.0 too. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) allows commercial
use, with appropriate credit, a license link and disclosure of modifications;
it does not imply NVIDIA endorsement.

Before distributing a paid binary, inventory the exact bundled dependencies
and include their required notices. That full distribution review has not been
done here. Choose a distinct product identity and check name availability before
spending on branding. The current model-derived name is not a competitive moat.

## Smallest useful validation

1. Give a reliable build to 15–20 relevant users. With consent, collect failure
   counts and device/app compatibility, not private transcripts or audio.
2. Measure whether they still use it after two weeks, how often they manually
   recover a paste, whether endings go missing, and time spent on setup/support.
3. Offer the clearly scoped paid package to those users. Actual purchases are
   stronger evidence than positive comments about the design.
4. Set release criteria: no known silent-loss cases in the speech fixtures;
   install/restart/uninstall proven on supported systems; tested recovery paths;
   and a support burden a small product can afford.

The redesign helps, but reliability is the product gate. Today's implementation
is a local development build; it is not yet evidence of readiness for a broad
commercial launch.
