{
  description = "Toodles publishing tools for Hugging Face and Cloudflare Pages";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixpkgs-unstable";

  outputs = { nixpkgs, ... }:
    let
      systems = [ "aarch64-darwin" "aarch64-linux" "x86_64-linux" ];
    in
    {
      devShells = nixpkgs.lib.genAttrs systems (system:
        let
          pkgs = nixpkgs.legacyPackages.${system};
          # Keep the hf CLI and the Python API used by hub/publish.py in sync.
          python = pkgs.python3.withPackages (ps: [ ps.huggingface-hub ]);
        in
        {
          default = pkgs.mkShellNoCC {
            packages = [ python pkgs.wrangler ];
          };
        });
    };
}
