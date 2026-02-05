<script lang="ts">
	/**
	 * Minimal Threlte test page - bypasses all custom wrappers
	 */
	import { Canvas } from '@threlte/core';
	import { T } from '@threlte/core';
</script>

<svelte:head>
	<title>Minimal Threlte Test</title>
</svelte:head>

<div class="container">
	<div class="info">
		<h1>Minimal Threlte Test</h1>
		<p>If you see colored cubes, Threlte is working correctly.</p>
		<p>Red = origin, Green = +X, Blue = +Z</p>
	</div>

	<div class="canvas-wrapper">
		<Canvas>
			<!-- Camera -->
			<T.PerspectiveCamera
				makeDefault
				position={[5, 5, 5]}
				fov={60}
				oncreate={(ref) => ref.lookAt(0, 0, 0)}
			/>

			<!-- Lights -->
			<T.AmbientLight intensity={0.5} />
			<T.DirectionalLight position={[10, 10, 10]} intensity={1} />

			<!-- Red cube at origin -->
			<T.Mesh position={[0, 0, 0]}>
				<T.BoxGeometry args={[1, 1, 1]} />
				<T.MeshStandardMaterial color="red" />
			</T.Mesh>

			<!-- Green cube on +X -->
			<T.Mesh position={[2, 0, 0]}>
				<T.BoxGeometry args={[0.5, 0.5, 0.5]} />
				<T.MeshStandardMaterial color="green" />
			</T.Mesh>

			<!-- Blue cube on +Z -->
			<T.Mesh position={[0, 0, 2]}>
				<T.BoxGeometry args={[0.5, 0.5, 0.5]} />
				<T.MeshStandardMaterial color="blue" />
			</T.Mesh>
		</Canvas>
	</div>
</div>

<style>
	.container {
		width: 100%;
		height: 100vh;
		background: #000;
		color: white;
		font-family: system-ui, sans-serif;
	}

	.info {
		position: fixed;
		top: 20px;
		left: 20px;
		z-index: 100;
		background: rgba(0, 0, 0, 0.8);
		padding: 16px;
		border-radius: 8px;
		border: 1px solid #333;
	}

	h1 {
		margin: 0 0 8px 0;
		font-size: 16px;
		color: #00ff88;
	}

	p {
		margin: 4px 0;
		font-size: 12px;
		color: #888;
	}

	.canvas-wrapper {
		position: fixed;
		inset: 0;
	}
</style>
