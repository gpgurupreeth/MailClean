/**
 * MailClean Pro — Root Application Component
 * Mavrix Technologies
 */

import React from 'react';
import Layout from './components/layout/Layout.jsx';
import MainWorkflow from './pages/MainWorkflow.jsx';
import './styles/index.css';

function App() {
  return (
    <Layout>
      <MainWorkflow />
    </Layout>
  );
}

export default App;
