{
  description = "Themes for Mochy Music";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
    flake-utils.url = "github:numtide/flake-utils";
  };

  outputs = {
    nixpkgs,
    flake-utils,
    ...
  }:
    flake-utils.lib.eachDefaultSystem (system: let
      pkgs = import nixpkgs {inherit system;};
    in {
      devShells.default = pkgs.mkShell {
        packages = with pkgs; [
          python314
          uv

          # theme builds render art: rsvg-convert for SVG, magick to centre glyphs
          librsvg
          imagemagick
        ];

        # uv manages the venv, but on Nix's Python rather than one it downloads
        UV_PYTHON = "${pkgs.python314}/bin/python3";
        UV_PYTHON_DOWNLOADS = "never";
      };
    });
}
